import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import app as backend_app
from backend.app import app, init_db, scan_message, scan_url, validate_language
from backend.explainers import TemplateExplainer, generate_explanation
from backend.ml_features import extract_features
from backend.ml_model import _load_model


class LocalizationTests(unittest.TestCase):
    def setUp(self):
        self.database_directory = tempfile.TemporaryDirectory()
        backend_app.DATABASE_PATH = Path(self.database_directory.name) / "test.sqlite3"
        backend_app._report_attempts.clear()
        init_db()
        self.client = app.test_client()

    def tearDown(self):
        self.database_directory.cleanup()

    def test_scan_localizes_reason_objects_without_changing_score(self):
        english = scan_url("https://paypal-login.example/verify", "en")
        sinhala = scan_url("https://paypal-login.example/verify", "si")

        self.assertEqual(english["score"], sinhala["score"])
        self.assertEqual(english["riskLevel"], sinhala["riskLevel"])
        reason = next(reason for reason in sinhala["reasons"] if reason["code"] == "brand_mismatch")
        self.assertEqual(reason["params"], {"brand": "paypal"})
        self.assertIn("TODO: native speaker review", reason["text"])

    def test_scan_route_defaults_language_and_rejects_unknown_language(self):
        default_response = self.client.post("/scan", json={"url": "example.com"})
        invalid_response = self.client.post("/scan", json={"url": "example.com", "lang": "fr"})

        self.assertEqual(default_response.status_code, 200)
        self.assertIsInstance(default_response.json["reasons"][0], dict)
        model_reason = next(
            reason
            for reason in default_response.json["reasons"]
            if reason["code"] == "ml_phishing_probability"
        )
        self.assertIn("percentage", model_reason["params"])
        self.assertGreaterEqual(default_response.json["score"], 0)
        self.assertLessEqual(default_response.json["score"], 100)
        self.assertEqual(invalid_response.status_code, 400)

    def test_missing_model_is_reported_as_service_unavailable(self):
        import backend.ml_model as ml_model

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(ml_model, "MODEL_PATH", Path(directory) / "missing.json"):
                _load_model.cache_clear()
                response = self.client.post("/scan", json={"url": "example.com"})
                _load_model.cache_clear()

        self.assertEqual(response.status_code, 503)

    def test_llm_stub_falls_back_to_templates_when_key_is_configured(self):
        with patch.dict(os.environ, {"PHISHGUARD_LLM_API_KEY": ""}):
            template_result = scan_url("https://unlisted-demo-site.test", "en")
        with patch.dict(os.environ, {"PHISHGUARD_LLM_API_KEY": "test-key"}):
            llm_result = scan_url("https://unlisted-demo-site.test", "en")

        self.assertEqual(llm_result["explanation"], template_result["explanation"])
        self.assertEqual(llm_result["score"], template_result["score"])

    def test_feature_extraction_handles_ip_hosts_and_ports(self):
        features = extract_features("http://user:pass@192.0.2.1:8080/login")

        self.assertEqual(features["has_ip"], 1)
        self.assertEqual(features["subdomain_count"], 0)
        self.assertEqual(features["suspicious_keyword_count"], 1)

    def test_explanation_timeout_falls_back_to_template(self):
        class SlowExplainer:
            def explain(self, **kwargs):
                time.sleep(0.05)
                return "late response"

        result = generate_explanation(
            risk_level="unknown",
            trusted=False,
            blocklisted=False,
            reason_codes=[],
            lang="en",
            context={},
            api_key="test-key",
            llm_explainer=SlowExplainer(),
            template_explainer=TemplateExplainer({"unknown": "template fallback"}),
            timeout_seconds=0.001,
        )

        self.assertEqual(result, "template fallback")

    def test_validate_language_checks_requested_script(self):
        self.assertTrue(validate_language("Mostly English text", "en"))
        self.assertTrue(validate_language("සිංහල වාක්‍යයක්", "si"))
        self.assertTrue(validate_language("தமிழ் உரை", "ta"))
        self.assertFalse(validate_language("English text", "si"))
        self.assertFalse(validate_language("", "ta"))

    def test_message_scanner_returns_exact_pattern_and_link_spans(self):
        message = "URGENT: share your OTP at https://bank-check.test/login."
        with patch(
            "backend.app.scan_url",
            return_value={
                "id": "link-id",
                "url": "https://bank-check.test/login",
                "riskLevel": "unknown",
                "score": 0,
                "reasons": [],
                "explanation": "No URL signals.",
            },
        ) as mocked_scan:
            result = scan_message(message, "en")

        self.assertEqual(result["kind"], "message")
        self.assertEqual(message[result["links"][0]["start"]:result["links"][0]["end"]], "https://bank-check.test/login")
        self.assertEqual(mocked_scan.call_args.args[0], "https://bank-check.test/login")
        phrases = {match["phrase"] for pattern in result["patterns"] for match in pattern["matches"]}
        self.assertEqual(phrases, {"URGENT", "OTP"})
        self.assertEqual(result["riskLevel"], "suspicious")

    def test_message_scanner_ignores_placeholder_keywords_in_sinhala(self):
        result = scan_message("TODO: native speaker review", "si")

        self.assertEqual(result["patterns"], [])
        self.assertEqual(result["riskLevel"], "unknown")

    def test_message_scanner_extracts_domains_without_a_scheme(self):
        with patch(
            "backend.app.scan_url",
            return_value={
                "id": "link-id",
                "url": "https://parcel-check.test/status",
                "riskLevel": "unknown",
                "score": 0,
                "reasons": [],
                "explanation": "No URL signals.",
            },
        ) as mocked_scan:
            result = scan_message("Track this at parcel-check.test/status", "en")

        self.assertEqual(len(result["links"]), 1)
        self.assertEqual(result["links"][0]["text"], "parcel-check.test/status")
        self.assertEqual(mocked_scan.call_args.args[0], "parcel-check.test/status")

    def test_community_reports_need_confirmation_to_change_score(self):
        url = "https://example.com/community-check"
        first = self.client.post("/report", json={"url": url, "category": "phishing"})
        pending_scan = scan_url(url)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(pending_scan["communityReports"]["count"], 1)

        with patch.dict(os.environ, {"PHISHGUARD_ADMIN_PASSWORD": "test-secret"}):
            report_id = self.client.get(
                "/admin/reports",
                headers={"Authorization": "Bearer test-secret"},
            ).json[0]["id"]
            confirmed = self.client.patch(
                f"/admin/reports/{report_id}",
                json={"status": "confirmed"},
                headers={"Authorization": "Bearer test-secret"},
            )
        confirmed_scan = scan_url(url)

        self.assertEqual(confirmed.status_code, 200)
        self.assertEqual(confirmed_scan["score"], min(100, pending_scan["score"] + 10))
        self.assertEqual(confirmed_scan["communityReports"]["confirmedCount"], 1)

    def test_admin_report_list_requires_the_configured_password(self):
        with patch.dict(os.environ, {"PHISHGUARD_ADMIN_PASSWORD": "test-secret"}):
            unauthorized = self.client.get("/admin/reports")
            authorized = self.client.get(
                "/admin/reports",
                headers={"Authorization": "Bearer test-secret"},
            )

        self.assertEqual(unauthorized.status_code, 401)
        self.assertEqual(authorized.status_code, 200)

    def test_report_rate_limit_and_database_do_not_store_ip(self):
        for index in range(5):
            response = self.client.post(
                "/report",
                json={"url": f"https://report-{index}.example", "category": "other"},
            )
            self.assertEqual(response.status_code, 201)
        limited = self.client.post(
            "/report",
            json={"url": "https://report-over-limit.example", "category": "other"},
        )

        self.assertEqual(limited.status_code, 429)
        with backend_app._connect() as connection:
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(reports)")}
        self.assertNotIn("ip_address", columns)

    def test_dashboard_stores_aggregate_counts_without_scan_urls(self):
        self.client.post(
            "/scan-message",
            json={"text": "You won a prize. Claim your reward now.", "lang": "en"},
        )
        response = self.client.get("/dashboard?lang=en")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["totalScans"], 1)
        self.assertEqual(response.json["scamOfWeek"]["code"], "prize_lottery")
        with backend_app._connect() as connection:
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(scan_stats)")}
        self.assertNotIn("url", columns)
        self.assertNotIn("message", columns)


if __name__ == "__main__":
    unittest.main()
