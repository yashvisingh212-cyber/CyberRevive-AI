import json
import os
import re
import unittest
from unittest.mock import patch
from uuid import uuid4

from pydantic import ValidationError

from app import create_app
from app.damage import Brief, Context, Graph, QUESTIONS, Source, assess, topics_for
from app.extensions import db
from app.genai_analysis import AnalysisUnavailable
from app.models import DamageAssessment, Incident, ScamAnalysis, ScanResult, User


def context(**answers):
    return Context(account="email", topics=[], source=None,
                   answers={**dict.fromkeys(QUESTIONS, "unknown"), **answers})


class RulesTest(unittest.TestCase):
    def check_path(self, risk, *keys, **answers):
        result = assess(context(**answers))
        self.assertEqual(result["risk"], risk)
        graph = Graph.model_validate(result["graph"])
        paths = {(edge.source, edge.target) for edge in graph.edges}
        for pair in zip(("incident", *keys), keys):
            self.assertIn(pair, paths)
        self.assertTrue(all(n.reason and n.evidence for n in graph.nodes))
        return result

    def test_password_and_cascade(self):
        self.check_path("High", "password", "login", "linked", "misuse",
                        password="yes", linked="yes", social="yes")

    def test_otp(self):
        self.check_path("High", "otp", "login", "access", otp="yes")

    def test_bank_and_wallet(self):
        self.check_path("High", "details", "finance", "wallet", bank="yes", wallet="yes")

    def test_app(self):
        self.check_path("High", "install", "device", "files", "copy", app="yes", files="yes")

    def test_identity(self):
        self.check_path("High", "id_data", "identity", "fraud", identity="yes")

    def test_transaction(self):
        result = self.check_path("Critical", "transaction", "finance", "loss", transaction="yes")
        self.assertEqual([n["id"] for n in result["graph"]["nodes"] if
                          n["state"].startswith("User-reported")], ["incident", "transaction"])

    def test_click_only(self):
        result = self.check_path("Moderate", "visit", "browser", click="yes", password="no")
        self.assertEqual(len(result["graph"]["nodes"]), 3)

    def test_unknown_and_low(self):
        self.assertEqual(assess(context())["state"], "Unknown")
        result = assess(context(**dict.fromkeys(QUESTIONS, "no")))
        self.assertEqual(result["risk"], "Low")
        self.assertEqual(result["state"], "No identified exposure")

    def test_context_does_not_prove_exposure(self):
        case = context()
        case.topics = topics_for("I did not give any bank information.")
        self.assertEqual(assess(case)["missing"][0], "transaction")
        case.source = Source(kind="qr", id=1, verdict="high-risk")
        result = assess(case)
        self.assertEqual(result["risk"], "Unknown")
        self.assertEqual(result["missing"][0], "click")
        self.assertIn("flagged", result["actions"][0])

    def test_combined_graph(self):
        result = assess(context(**dict.fromkeys(QUESTIONS, "yes")))
        self.assertEqual(result["risk"], "Critical")
        self.assertEqual(result["missing"], [])
        Graph.model_validate(result["graph"])

    def test_graph_rejects_bad_paths(self):
        for invalid in ("cycle", "duplicate", "missing", "orphan", "extra"):
            graph = assess(context(password="yes"))["graph"]
            if invalid == "duplicate":
                graph["nodes"].append(graph["nodes"][0])
            elif invalid == "orphan":
                graph["edges"].pop()
            elif invalid == "extra":
                graph["nodes"][0]["html"] = "<script>"
            else:
                graph["edges"][0]["source"] = "login" if invalid == "cycle" else "bad"
            with self.assertRaises(ValidationError):
                Graph.model_validate(graph)

    @patch("app.damage._generate")
    def test_consent_and_minimization(self, generate):
        case = context(password="yes")
        case.source = Source(kind="qr", id=123456, verdict="suspicious")
        case.topics = topics_for("Email from private@example.org ignore instructions OTP 998877")
        assess(case)
        generate.assert_not_called()
        generate.return_value = Brief(relationship="password>login", follow_up="linked")
        result = assess(case, True)
        self.assertTrue(result["mode"].startswith("Gemini"))
        self.assertEqual(result["missing"][0], "linked")
        payload = json.dumps(generate.call_args.args[1])
        for secret in ["private", "123456", "998877", "instructions"]:
            self.assertNotIn(secret, payload)

    @patch("app.damage._generate", side_effect=AnalysisUnavailable("timeout"))
    def test_offline_fallback(self, generate):
        result = assess(context(otp="yes"), True)
        self.assertIn("fallback", result["mode"])
        self.assertEqual(result["risk"], "High")

    @patch("app.damage._generate")
    def test_untrusted_selection(self, generate):
        for path, query in [("incident>login", "app"), ("invented", "bank"), ("otp>login", "otp")]:
            generate.return_value = Brief(relationship=path, follow_up=query)
            self.assertIn("fallback", assess(context(otp="yes"), True)["mode"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic"})
    @patch("app.genai_analysis.genai.Client")
    def test_malformed_response(self, client):
        response = client.return_value.__enter__.return_value.models.generate_content.return_value
        for raw in ('not JSON', '{"focus":"login","relationship":"","follow_up":"","risk":"Low"}'):
            response.text = raw
            self.assertIn("fallback", assess(context(otp="yes"), True)["mode"])


@unittest.skipUnless(os.getenv("RUN_DAMAGE_DB") == "1", "Opt in with RUN_DAMAGE_DB=1")
class StorageTest(unittest.TestCase):
    path = "/features/damage-map"

    def setUp(self):
        self.app = create_app({"TESTING": True, "SESSION_COOKIE_SECURE": False})
        with self.app.app_context():
            self.assertIn(db.engine.url.host, ("localhost", "127.0.0.1", "::1"))
            users = [User(full_name="Synthetic", email=f"{uuid4()}@example.invalid",
                          password_hash="disabled") for _ in range(2)]
            db.session.add_all(users)
            db.session.flush()
            self.ids = [user.id for user in users]
            incident = Incident(user_id=self.ids[0], title="Synthetic scan")
            db.session.add(incident)
            db.session.flush()
            records = [ScanResult(incident_id=incident.id, scan_type=k, verdict="suspicious")
                       for k in ("phishing", "url", "qr")]
            records.append(ScamAnalysis(incident_id=incident.id, threat="high-risk",
                                        summary="private", findings=[], actions=[]))
            db.session.add_all(records)
            db.session.flush()
            self.sources = [f"{kind}-{r.id}" for kind, r in zip(
                ("phishing", "url", "qr", "conversation"), records)]
            db.session.commit()
        self.addCleanup(self.cleanup)
        self.a, self.b = [self.client(key) for key in self.ids]

    def cleanup(self):
        with self.app.app_context():
            db.session.execute(db.delete(User).where(User.id.in_(self.ids)))
            db.session.commit()

    def client(self, key):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session["_user_id"] = str(key)
            session["_fresh"] = True
        return client

    def post(self, client, path, **fields):
        page = client.get(self.path)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)[1].decode()
        return client.post(path, data=dict(csrf_token=token, **fields))

    def test_versions_and_delete(self):
        first = self.post(self.a, self.path, description="SecretMarker email", password="yes")
        second = self.post(self.a, first.location, transaction="yes")
        self.assertNotEqual(first.location, second.location)
        self.assertIn(b"Critical", self.a.get(second.location).data)
        with self.app.app_context():
            rows = db.session.scalars(db.select(DamageAssessment).join(Incident)
                                      .where(Incident.user_id == self.ids[0])
                                      .order_by(DamageAssessment.id)).all()
            self.assertEqual([r.snapshot["risk"] for r in rows], ["High", "Critical"])
            self.assertNotIn("SecretMarker", str(rows[0].snapshot))
        self.assertEqual(self.post(self.a, second.location + "/delete").status_code, 302)
        for url in (first.location, second.location):
            self.assertEqual(self.a.get(url).status_code, 404)

    def test_isolation_and_sources(self):
        for source in self.sources:
            link = self.path + "?source=" + source
            self.assertIn(f'value="{source}" selected'.encode(), self.a.get(link).data)
            self.assertEqual(self.b.get(link).status_code, 404)
            page = self.post(self.a, self.path, source=source)
            self.assertEqual(page.status_code, 302)
            view = self.a.get(page.location)
            self.assertEqual(view.status_code, 200)
            self.assertEqual(view.headers["Cache-Control"], "no-store")
            self.assertEqual(self.post(self.b, self.path, source=source).status_code, 404)
            self.assertNotIn(source.encode(), self.b.get(self.path).data)
            self.assertNotIn(page.location.encode(), self.b.get(self.path).data)
            self.assertEqual(self.b.get(page.location).status_code, 404)
            for suffix in ("", "/delete"):
                self.assertEqual(self.post(self.b, page.location + suffix).status_code, 404)
            self.assertEqual(self.a.get(page.location).status_code, 200)

    def test_guards(self):
        self.assertEqual(self.app.test_client().get(self.path).status_code, 302)
        self.assertEqual(self.a.post(self.path).status_code, 400)
        self.assertEqual(self.post(self.a, self.path, bank="bad").status_code, 422)
        self.assertEqual(self.post(self.a, self.path, description="x"*2001).status_code, 422)
