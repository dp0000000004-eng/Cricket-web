import os
from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase
from django.contrib.sessions.middleware import SessionMiddleware

from .views import otp_sender


class OtpSenderTests(SimpleTestCase):
    def test_each_call_replaces_saved_otp_session_data(self):
        request = RequestFactory().get("/")
        SessionMiddleware(lambda request: None).process_request(request)

        with patch.dict(os.environ, {
            "otp_min_range": "100000",
            "otp_max_range": "999999",
        }), patch("bigCameL.views.secrets.randbelow", side_effect=[12345, 654321]):
            first_otp = otp_sender(request)
            first_data = request.session["saved_otp"].copy()

            second_otp = otp_sender(request)
            second_data = request.session["saved_otp"]

        self.assertEqual(first_otp, "112345")
        self.assertEqual(second_otp, "754321")
        self.assertNotEqual(first_data["otp"], second_data["otp"])
        self.assertEqual(second_data["expires_at"], second_data["created_at"] + 600)
        self.assertEqual(second_data["resend_at"], second_data["created_at"] + 60)
