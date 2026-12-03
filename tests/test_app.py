import os
import unittest
from unittest.mock import patch

os.environ.setdefault('SECRET_KEY', 'test-import-secret')
from app import create_app


class SpeedTestAppTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False})
        self.client = self.app.test_client()

    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"NETPULSE", response.data)

    @patch("app.perform_speed_test")
    def test_run_test_displays_result(self, mock_test):
        mock_test.return_value = {
            "download": 100.25, "upload": 20.5, "ping": 12.0,
            "isp": "Example ISP", "country": "MA", "server": "Casablanca",
        }
        response = self.client.post("/run-test")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"100.25", response.data)
        self.assertIn(b"Example ISP", response.data)

    @patch("app.perform_speed_test", side_effect=TimeoutError())
    def test_failure_is_handled(self, _mock_test):
        response = self.client.post("/run-test", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Le test n'a pas pu aboutir".encode(), response.data)

    def test_csrf_is_required(self):
        csrf_app = create_app({"TESTING": True, "SECRET_KEY": "test-secret"})
        csrf_client = csrf_app.test_client()
        response = csrf_client.post("/run-test")
        self.assertEqual(response.status_code, 400)

    def test_security_headers(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])


if __name__ == "__main__":
    unittest.main()
