import os
import re
import unittest
from unittest.mock import patch
from uuid import uuid4

from app import create_app
from app.damage import Context, QUESTIONS, assess
from app.extensions import db
from app.genai_analysis import AnalysisUnavailable
from app.models import Incident, RecoveryEvent, RecoveryPlan, RecoveryVersion, User
from app.recovery import (ACTIONS, ACTIVE, DONE, NA, PENDING, UNABLE, build_tasks,
                          change_status, guidance, progress, reconcile, validate_dependencies)


def snapshot(account="email", **values):
    return assess(Context(account=account, answers={**dict.fromkeys(QUESTIONS, "unknown"), **values},
                          topics=[], source=None))


def plan(**fields):
    return build_tasks(snapshot(**fields))


class RecoveryRules(unittest.TestCase):
    def test_payment_urgency(self):
        tasks = plan(transaction="yes", app="yes", wallet="yes")
        self.assertEqual(progress(tasks)["critical"], ["bank", "report", "block"])
        self.assertEqual(progress(tasks)["next"], "bank")
        self.assertIn("wallet", tasks)
        self.assertTrue(all(not tasks[k]["requires"] for k in progress(tasks)["critical"]))

    def test_password(self):
        tasks = plan(password="yes")
        self.assertTrue({"password", "sessions", "mfa", "settings"} <= tasks.keys())
        self.assertNotIn("bank", tasks)

    def test_linked_email(self):
        tasks = plan(password="yes", linked="yes", social="yes")
        self.assertIn("email", tasks)
        self.assertEqual(tasks["linked"]["requires"], ["settings"])
        self.assertEqual(tasks["linked"]["priority"], "High")

    def test_otp(self):
        tasks = plan(account="wallet", otp="yes")
        self.assertIn("bank", tasks)
        self.assertEqual(tasks["otp"]["priority"], "Critical")
        self.assertNotIn("password", tasks)

    def test_social_identity(self):
        tasks = plan(account="social", password="yes", identity="yes")
        self.assertIn("identity", tasks)
        self.assertIn("social", tasks)
        self.assertNotIn("email", tasks)

    def test_device(self):
        tasks = plan(app="yes", files="yes", password="yes")
        self.assertTrue({"permissions", "scan", "files"} <= tasks.keys())
        self.assertNotIn("password", progress(tasks)["ready"])
        for state in (DONE, ACTIVE):
            with self.assertRaises(ValueError):
                change_status(tasks, "password", state)
        self.assertIn("password", progress(change_status(tasks, "trusted", DONE))["ready"])

    def test_click_only(self):
        self.assertEqual(set(plan(click="yes")), {"phishing", "clarify", "evidence", "monitor"})

    def test_insufficient(self):
        self.assertEqual(set(plan()), {"clarify", "evidence", "monitor"})

    def test_invalid_snapshot(self):
        for key, bad in (("version", 2), ("risk", "Low"), ("missing", []), ("graph", {})):
            with self.assertRaises(ValueError):
                build_tasks({**snapshot(), key: bad})

    def test_cycle(self):
        tasks = plan()
        tasks["monitor"]["requires"] = ["clarify"]
        tasks["clarify"]["requires"] = ["monitor"]
        with self.assertRaisesRegex(ValueError, "Circular"):
            validate_dependencies(tasks)

    def test_invalid_dependency(self):
        for key, dep in [("monitor", "bad"), ("report", "monitor")]:
            tasks = plan(transaction="yes")
            tasks[key]["requires"] = [dep]
            with self.assertRaises(ValueError):
                validate_dependencies(tasks)

    def test_progress(self):
        tasks = change_status(plan(), "clarify", NA)
        tasks = change_status(tasks, "monitor", DONE)
        self.assertEqual(progress(tasks)["percent"], 50)
        self.assertTrue(progress(change_status(tasks, "evidence", DONE))["complete"])
        for key in tasks:
            tasks = change_status(tasks, key, NA)
        self.assertFalse(progress(tasks)["complete"])

    def test_unable(self):
        tasks = change_status(plan(transaction="yes"), "bank", UNABLE)
        self.assertIn("bank", progress(tasks)["critical"])
        self.assertEqual(progress(tasks)["next"], "report")
        self.assertTrue(ACTIONS["bank"][3])
        self.assertIn("bank", progress(change_status(tasks, "bank", NA))["critical"])

    def test_reopen(self):
        t = plan(app="yes", password="yes")
        for key in ["trusted", "settings", "mfa"]:
            t = change_status(t, key, DONE)
        t = change_status(t, "trusted", NA)
        self.assertTrue(t["mfa"]["review"])
        self.assertEqual(t["settings"]["status"], PENDING)

    def test_regenerate(self):
        old = change_status(plan(password="yes"), "password", DONE)
        self.assertEqual(reconcile(plan(password="yes"), old), old)
        updated = reconcile(plan(password="yes", app="yes"), old)
        self.assertTrue(updated["password"]["review"])
        self.assertEqual(old["password"]["status"], DONE)

    def test_unchanged_credentials_survive_unrelated_document_report(self):
        old = change_status(plan(password="yes"), "password", DONE)
        updated = reconcile(plan(password="yes", identity="yes"), old)
        self.assertEqual(updated["password"]["status"], DONE)
        self.assertIn("identity", updated)

    def test_blocked_review_survives_noop(self):
        old = change_status(plan(password="yes"), "password", DONE)
        updated = reconcile(plan(password="yes", app="yes"), old)
        self.assertTrue(change_status(updated, "password", PENDING)["password"]["review"])

    @patch("app.recovery._generate")
    def test_decline(self, call):
        self.assertEqual(guidance(snapshot(), plan())["mode"], "Local rules")
        call.assert_not_called()

    @patch("app.recovery._generate", side_effect=AnalysisUnavailable("offline"))
    def test_offline(self, call):
        self.assertIn("fallback", guidance(snapshot(), plan(), True)["mode"])

    @patch.dict(os.environ, {"GEMINI_API_KEY": "synthetic"})
    @patch("app.genai_analysis.genai.Client")
    def test_bad_ai(self, client):
        response = client.return_value.__enter__.return_value.models.generate_content.return_value
        for raw in ("invalid", '{"focus":"bank","question":"otp","alternative":"specific","explanation":"impact"}',
                    '{"focus":"monitor","question":"otp","alternative":"unsafe","explanation":"reason"}'):
            response.text = raw
            self.assertIn("fallback", guidance(snapshot(), plan(), True)["mode"])

    def test_bounded_ai(self):
        def select(prompt, payload, schema):
            self.assertEqual(set(payload), {"risk", "state", "actions", "questions"})
            return schema(focus="monitor", question="otp", alternative="assisted", explanation="impact")
        with patch("app.recovery._generate", side_effect=select):
            tasks = plan(transaction="yes")
            self.assertEqual(guidance(snapshot(transaction="yes"), tasks, True)["mode"], "Gemini-assisted")
            self.assertEqual(progress(tasks)["next"], "bank")


@unittest.skipUnless(os.getenv("RUN_DAMAGE_DB") == "1", "Opt in with RUN_DAMAGE_DB=1")
class RecoveryStorage(unittest.TestCase):
    path = "/features/recovery"
    damage = "/features/damage-map"

    def setUp(self):
        self.app = create_app({"TESTING": True, "SESSION_COOKIE_SECURE": False})
        with self.app.app_context():
            self.assertIn(db.engine.url.host, ("localhost", "127.0.0.1", "::1"))
            users = [User(full_name="Synthetic", email=f"{uuid4()}@example.invalid",
                          password_hash="disabled") for _ in range(2)]
            db.session.add_all(users)
            db.session.flush()
            self.ids = [u.id for u in users]
            db.session.commit()
        self.addCleanup(self.cleanup)
        self.a, self.b = self.app.test_client(), self.app.test_client()
        for client, key in zip((self.a, self.b), self.ids):
            with client.session_transaction() as session:
                session["_user_id"] = str(key)
        self.fields = dict(account="email", password="yes", app="yes")
        self.source = self.post(self.a, self.damage, **self.fields).location
        self.key = self.source.split("/")[-1]
        self.url = self.post(self.a, self.path, assessment=self.key).location

    def cleanup(self):
        with self.app.app_context():
            db.session.execute(db.delete(User).where(User.id.in_(self.ids)))
            db.session.commit()

    def post(self, client, path, **fields):
        token = re.search(rb'name="csrf_token" value="([^"]+)"', client.get(self.path).data)[1].decode()
        return client.post(path, data=dict(csrf_token=token, **fields))

    def versions(self):
        with self.app.app_context():
            return db.session.scalars(db.select(RecoveryVersion).join(RecoveryPlan).join(Incident)
                                      .where(Incident.user_id == self.ids[0])
                                      .order_by(RecoveryVersion.assessment_id)).all()

    def save(self, task, status, revision=1):
        return self.post(self.a, self.url, task=task, status=status, revision=str(revision))

    def test_persistence(self):
        self.assertEqual(self.save("trusted", DONE).status_code, 303)
        self.assertEqual(self.versions()[0].tasks["trusted"]["status"], DONE)
        view = self.a.get(self.url)
        self.assertIn(b"Now available", view.data)
        self.assertEqual(view.headers["Cache-Control"], "no-store")
        self.assertIn(b"tasks completed", self.a.get("/dashboard").data)

    def test_idempotence(self):
        self.assertEqual(self.post(self.a, self.path, assessment=self.key).location, self.url)
        self.assertEqual(len(self.versions()), 1)

    def test_authorization(self):
        self.assertEqual(self.b.get(self.url).status_code, 404)
        self.assertEqual(self.post(self.b, self.url, task="trusted", status=DONE, revision="1").status_code, 404)
        self.assertEqual(self.post(self.b, self.path, assessment=self.key).status_code, 404)
        self.assertNotIn(self.url.encode(), self.b.get(self.path).data)
        self.assertEqual(self.app.test_client().get(self.url).status_code, 302)

    def test_input(self):
        self.assertEqual(self.a.post(self.url).status_code, 400)
        self.assertEqual(self.a.post(self.path).status_code, 400)
        self.assertEqual(self.save("invalid", DONE).status_code, 422)
        self.assertEqual(self.save("trusted", "secure").status_code, 422)
        self.assertEqual(self.save("password", DONE).status_code, 422)
        self.assertEqual(self.save("trusted", DONE, 99).status_code, 409)

    def test_revision(self):
        self.save("trusted", DONE)
        self.save("password", DONE, 2)
        self.post(self.a, self.source, **self.fields, transaction="yes")
        old, new = self.versions()
        self.assertEqual(old.tasks["password"]["status"], DONE)
        self.assertEqual(new.tasks["trusted"]["status"], DONE)
        self.assertTrue(new.tasks["password"]["review"])
        self.assertIn("report", new.tasks)
        self.assertEqual(self.save("trusted", ACTIVE, 3).status_code, 409)
        self.assertIn(b"Historical version", self.a.get(self.url).data)
        self.assertIn(b"Review after changed evidence", self.a.get(f"/recovery/{new.id}").data)

    @patch("app.recovery._generate")
    def test_archive_immutable(self, generate):
        self.post(self.a, self.source, **self.fields, transaction="yes")
        result = self.post(self.a, self.path, assessment=self.key, consent="yes")
        self.assertEqual(result.location, self.url)
        generate.assert_not_called()
        self.assertEqual(self.versions()[0].revision, 1)

    def test_first_generation_from_older_assessment(self):
        first = self.post(self.a, self.damage, identity="yes").location
        latest = self.post(self.a, first, transaction="yes").location
        response = self.post(self.a, self.path, assessment=first.split("/")[-1])
        self.assertIn(b"Historical version", self.a.get(response.location).data)
        self.assertEqual(self.versions()[-1].assessment_id, int(latest.split("/")[-1]))
        self.assertIn(b"critical unresolved", self.a.get(self.path).data)

    def test_task_reappears(self):
        self.save("trusted", DONE)
        self.post(self.a, self.source, password="yes")
        self.post(self.a, self.source, **self.fields)
        self.assertTrue(self.versions()[-1].tasks["trusted"]["review"])

    def test_completion_and_stale_form(self):
        tasks = self.versions()[0].tasks
        revision = 1
        while progress(tasks)["next"]:
            key = progress(tasks)["next"]
            self.assertEqual(self.save(key, DONE, revision).status_code, 303)
            tasks = change_status(tasks, key, DONE)
            revision += 1
        self.assertIn(b"Applicable checklist complete", self.a.get(self.url).data)
        self.assertEqual(self.save("trusted", PENDING, 1).status_code, 409)
        self.assertEqual(self.versions()[0].tasks, tasks)

    def test_alternative_and_delete(self):
        self.save("trusted", UNABLE)
        self.assertIn(b"assisted recovery", self.a.get(self.url).data)
        self.post(self.a, self.source + "/delete")
        self.assertFalse(self.versions())
        self.assertEqual(self.a.get(self.url).status_code, 404)
        with self.app.app_context():
            self.assertIsNone(db.session.scalar(db.select(RecoveryEvent).where(
                RecoveryEvent.version_id == int(self.url.split("/")[-1]))))
