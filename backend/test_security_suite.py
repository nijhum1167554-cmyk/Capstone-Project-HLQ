# test_security_suite.py

import html
import unittest
from app import app
from validators import (
    validate_registration_payload,
    validate_password,
    sanitize_string,
    validate_licence_application
)

class TestSecurityControls(unittest.TestCase):

    # 1. Server-Side Validation Tests
    def test_weak_password_rejected(self):
        valid, msg = validate_password("weak123")
        self.assertFalse(valid)
        self.assertIn("at least 10 characters", msg)

    def test_invalid_email_format_rejected(self):
        valid, _, msg = validate_registration_payload({
            "name": "Jane Doe",
            "email": "invalid-email-address",
            "password": "SecurePassword123!",
            "organization": "La Trobe"
        })
        self.assertFalse(valid)
        self.assertIn("valid email address", msg)

    # 2. XSS Protection Tests
    def test_xss_script_tags_escaped(self):
        malicious_input = '<script>alert("XSS")</script>'
        sanitized = sanitize_string(malicious_input)
        self.assertNotIn("<script>", sanitized)
        self.assertIn("&lt;script&gt;", sanitized)

    def test_xss_attribute_injection_escaped(self):
        malicious_input = '" onmouseover="alert(1)'
        sanitized = sanitize_string(malicious_input)
        self.assertNotIn('"', sanitized)
        self.assertIn("&quot;", sanitized)

    # 3. SQL Injection Parameter Handling
    def test_sql_injection_payload_treated_as_literal_string(self):
        # When parameterized (%s), this string is matched literally, not executed
        sqli_email = "admin@latrobe.edu.au' OR '1'='1"
        valid, cleaned, _ = validate_registration_payload({
            "name": "Admin Tester",
            "email": sqli_email,
            "password": "SecurePassword123!",
            "organization": "Test Org"
        })
        # The validator rejects malformed email strings before they even hit SQL
        self.assertFalse(valid)

    # 4. Role-Based Access Control Logic Simulation
    def test_rbac_access_control(self):
        def check_admin_route(user_role):
            if user_role != "admin":
                return 403  # Forbidden
            return 200      # OK

        # Applicant attempt
        self.assertEqual(check_admin_route("applicant"), 403)
        # Admin attempt
        self.assertEqual(check_admin_route("admin"), 200)
    # 5. Unauthenticated Profile Test
    def test_unauthenticated_profile(self):
        client = app.test_client()

        response = client.get("/api/profile")

        self.assertEqual(response.status_code, 401)


    # 6. Logout Invalidation Test
    def test_logout_invalidation(self):
        client = app.test_client()

        logout_response = client.post("/api/logout")

        self.assertEqual(logout_response.status_code, 200)

        profile_response = client.get("/api/profile")

        self.assertEqual(profile_response.status_code, 401)


    # 7. Stacked SQL Injection Test
    def test_stacked_sql_injection(self):
        client = app.test_client()

        response = client.post(
            "/api/login",
            json={
                "email": "'; DROP TABLE Users; --",
                "password": "anything"
            }
        )

        self.assertIn(response.status_code, [400, 401])


    # 8. Rate Limit Test
    def test_login_rate_limit(self):
        client = app.test_client()

        last_response = None

        for _ in range(6):
            last_response = client.post(
                "/api/login",
                json={
                    "email": "wrong-test@example.com",
                    "password": "wrong-password"
                }
            )

        self.assertEqual(last_response.status_code, 429)
if __name__ == '__main__':
    unittest.main()