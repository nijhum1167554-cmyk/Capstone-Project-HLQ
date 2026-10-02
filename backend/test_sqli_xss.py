# test_sqli_xss.py
import unittest
from app import app
from validators import sanitize_string, validate_registration_payload

class TestSecurityProtections(unittest.TestCase):

    def test_sqli_auth_bypass_rejected(self):
        """
        Verify that a SQL injection authentication-bypass payload
        cannot bypass the login query.
        """

        client = app.test_client()

        response = client.post(
            "/api/login",
            json={
                "email": "' OR '1'='1",
                "password": "SomePassword123!"
            }
        )

        self.assertEqual(response.status_code, 401)

        response_data = response.get_json()

        self.assertEqual(
            response_data["message"],
            "Invalid email or password"
        )

        print(
            f"[PASS - SQLi 1] Authentication bypass payload rejected "
            f"-> Status: {response.status_code}"
        )



    def test_xss_script_tags_escaped(self):
        """
        Verify <script> tags are converted to safe HTML character entities.
        """
        payload = "<script>alert('test')</script>"
        sanitized = sanitize_string(payload)

        # Ensure raw tags are removed and HTML entities are present
        self.assertNotIn("<script>", sanitized)
        self.assertIn("&lt;script&gt;", sanitized)
        self.assertIn("&lt;/script&gt;", sanitized)
        print(f"[PASS - XSS 1] Script tags safely escaped -> '{sanitized}'")

    def test_xss_img_onerror_payload(self):
        """
        Verify inline DOM event handlers (<img src=x onerror=alert(1)>) are escaped.
        """
        payload = "<img src=x onerror=alert(1)>"
        sanitized = sanitize_string(payload)

        self.assertNotIn("<img", sanitized)
        self.assertIn("&lt;img", sanitized)
        self.assertIn("&gt;", sanitized)
        print(f"[PASS - XSS 2] Event handler tags safely escaped -> '{sanitized}'")

    def test_xss_escaped_through_registration_payload(self):
        """
        Verify XSS payloads in user profile fields (name, organization)
        are sanitized during full payload validation.
        """
        user_input = {
            "name": "Jane <script>alert('XSS')</script>",
            "email": "jane@latrobe.edu.au",
            "password": "SecurePassword123!",
            "organization": "Health Org <img src=x onerror=prompt(1)>"
        }
        is_valid, cleaned_data, _ = validate_registration_payload(user_input)

        self.assertTrue(is_valid)
        self.assertNotIn("<script>", cleaned_data["name"])
        self.assertIn("&lt;script&gt;", cleaned_data["name"])
        self.assertNotIn("<img", cleaned_data["organization"])
        self.assertIn("&lt;img", cleaned_data["organization"])
        print(f"[PASS - XSS 3] Registration fields sanitized -> Name: '{cleaned_data['name']}'")


if __name__ == '__main__':
    unittest.main()