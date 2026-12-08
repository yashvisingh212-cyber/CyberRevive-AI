import unittest
from io import BytesIO
from unittest.mock import Mock, patch

import cv2
import requests
from PIL import Image
from werkzeug.datastructures import FileStorage

from app.link_scan import assess_url
from app.phishing import analyze_message
from app.qr_scan import decode_qr


class LinkScanTests(unittest.TestCase):
    def test_invalid_urls(self):
        for value in ("bad input", "javascript:alert(1)", "https://", "https://site.com:99999", "https://a..com"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                assess_url(value, "")

    @patch("app.link_scan.requests.post")
    @patch("app.link_scan.requests.get")
    def test_private_urls_and_unconsented_requests_stay_local(self, get, post):
        for value in (
            "https://python.org/private", "https://sub.python.org/", "http://127.0.0.1/",
            "https://username:secret@python.org/", "https://python.org/?token=secret",
            "https://python.org/#secret", "https://foo.github.io", "https://internal.local",
        ):
            with self.subTest(value=value):
                result = assess_url(value, "mock-key", True)
                self.assertNotEqual(result["risk"], "low-risk")
        self.assertEqual(assess_url("https://python.org", "mock-key")["risk"], "unknown")
        self.assertIn("no API key", assess_url("https://python.org", "", True)["reputation"])
        get.assert_not_called()
        post.assert_not_called()

    @patch("app.link_scan.requests.post", return_value=Mock(status_code=200))
    @patch("app.link_scan.requests.get", return_value=Mock(status_code=404))
    def test_consented_unknown_url_submission(self, get, post):
        result = assess_url("PYTHON.ORG", "mock-key", True)
        self.assertEqual(result["risk"], "unknown")
        self.assertIn("pending", result["reputation"])
        self.assertEqual(post.call_args.kwargs["data"], {"url": "https://python.org/"})
        self.assertFalse(get.call_args.kwargs["allow_redirects"])

    @patch("app.link_scan.requests.get")
    def test_report_rates_and_network_failure(self, get):
        get.return_value = Mock(status_code=200, **{"json.return_value": {
            "data": {"attributes": {"last_analysis_stats": {"malicious": 2}}},
        }})
        self.assertEqual(assess_url("https://python.org", "mock-key", True)["risk"], "high-risk")
        get.return_value.status_code = 429
        self.assertIn("rate limit", assess_url("https://python.org", "mock-key", True)["reputation"])
        get.side_effect = requests.Timeout
        self.assertIn("in time", assess_url("https://python.org", "mock-key", True)["reputation"])


class QRTests(unittest.TestCase):
    def test_png_and_jpeg(self):
        payload = "https://example.com/"
        qr = cv2.QRCodeEncoder_create().encode(payload)
        qr = cv2.copyMakeBorder(qr, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
        qr = cv2.resize(qr, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
        for extension in (".png", ".jpg"):
            success, data = cv2.imencode(extension, qr)
            self.assertTrue(success)
            self.assertEqual(decode_qr(FileStorage(stream=BytesIO(data.tobytes()))), payload)

    def test_invalid_and_unreadable(self):
        with self.assertRaisesRegex(ValueError, "valid PNG"):
            decode_qr(FileStorage(stream=BytesIO(b"not an image")))
        stream = BytesIO()
        Image.new("L", (100, 100), 255).save(stream, "PNG")
        stream.seek(0)
        with self.assertRaisesRegex(ValueError, "No readable"):
            decode_qr(FileStorage(stream=stream))


class MessageTests(unittest.TestCase):
    def test_missing_model_still_reports_warning_signs(self):
        result = analyze_message("Urgent: verify your account password immediately.", "missing.joblib")
        self.assertEqual(result["risk"], "suspicious")
        self.assertIsNone(result["confidence"])
        self.assertIn("Model unavailable", result["prediction"])


if __name__ == "__main__":
    unittest.main()
