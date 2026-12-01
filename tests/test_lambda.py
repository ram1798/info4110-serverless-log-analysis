import io
import json
import os
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "sample logs"
sys.path.insert(0, str(ROOT / "src" / "lambda"))
os.environ["SNS_TOPIC_ARN"] = "arn:aws:sns:ca-central-1:000000000000:info4110-security-alerts"


class FakeS3:
    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO((SAMPLES / Key.split("/")[-1]).read_bytes())}


class FakeSNS:
    def __init__(self):
        self.published = []

    def publish(self, **kwargs):
        self.published.append(kwargs)


sys.modules["boto3"] = types.SimpleNamespace(client=lambda name: None)
import lambda_function  # noqa: E402
from detection_rules import evaluate_event  # noqa: E402


def s3_event(key):
    return {"Records": [{"s3": {"bucket": {"name": "test-bucket"}, "object": {"key": key}}}]}


class HandlerTests(unittest.TestCase):
    def run_handler(self, filename):
        lambda_function.s3 = FakeS3()
        lambda_function.sns = FakeSNS()
        result = lambda_function.lambda_handler(s3_event(f"incoming/{filename}"), None)
        return result["results"][0], lambda_function.sns.published

    def test_normal_login_sends_no_alert(self):
        result, published = self.run_handler("normal-login.json")
        self.assertEqual(result["status"], "no_threats")
        self.assertEqual(published, [])

    def test_suspicious_login_sends_alert(self):
        result, published = self.run_handler("suspicious-login.json")
        self.assertEqual(result["status"], "alert_sent")
        self.assertEqual(len(published), 1)
        self.assertIn("REPEATED_FAILED_LOGINS", published[0]["Message"])
        self.assertIn("PRIVILEGED_ACCOUNT_LOGIN_FAILURE", published[0]["Message"])
        self.assertTrue(published[0]["Subject"].startswith("[HIGH]"))
        self.assertLessEqual(len(published[0]["Subject"]), 100)

    def test_unusual_ip_login(self):
        result, published = self.run_handler("unusual-ip-login.json")
        self.assertEqual(result["findings"], 1)
        self.assertIn("LOGIN_FROM_UNUSUAL_IP", published[0]["Message"])

    def test_mixed_batch_flags_only_bad_events(self):
        result, published = self.run_handler("mixed-batch.json")
        self.assertEqual(result["findings"], 2)
        self.assertIn("PERMISSION_CHANGE", published[0]["Message"])
        self.assertIn("RESTRICTED_RESOURCE_ACCESS", published[0]["Message"])

    def test_invalid_log_does_not_crash(self):
        result, published = self.run_handler("invalid-log.json")
        self.assertEqual(result["status"], "invalid_log")
        self.assertEqual(published, [])


class RuleTests(unittest.TestCase):
    def test_failed_attempts_below_threshold_not_flagged(self):
        event = {"event_type": "login", "username": "bob", "status": "failed",
                 "failed_attempts": 2, "source_ip": "192.0.2.5"}
        self.assertEqual(evaluate_event(event), [])

    def test_bad_ip_value_treated_as_untrusted(self):
        event = {"event_type": "login", "username": "bob", "status": "success",
                 "source_ip": "not-an-ip"}
        self.assertEqual(evaluate_event(event)[0]["rule"], "LOGIN_FROM_UNUSUAL_IP")


if __name__ == "__main__":
    unittest.main(verbosity=2)
