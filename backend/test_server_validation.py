# test_server_validation.py
import unittest
from validators import validate_registration_payload, validate_licence_application

class TestServerSideValidation(unittest.TestCase):

    def test_personal_email_rejected(self):
        payload = {
            "name": "Alex Smith",
            "email": "alex@gmail.com",
            "password": "StrongPassword123!",
            "organization": "La Trobe University"
        }

        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)

        self.assertFalse(is_valid)
        self.assertIn("institutional email", error_msg)

    def test_institutional_email_accepted(self):
        payload = {
            "name": "Alex Smith",
            "email": "alex@latrobe.edu.au",
            "password": "StrongPassword123!",
            "organization": "La Trobe University"
        }

        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)

        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")

    def test_short_password_rejected(self):
        """Test that a password like '123' fails validation immediately."""
        payload = {
            "name": "Alex Smith",
            "email": "alex@latrobe.edu.au",
            "password": "123",  # Under minimum length requirement
            "organization": "La Trobe University"
        }
        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)
        print(f"\n[Test 1] Password '123' -> Valid: {is_valid} | Error: {error_msg}")
        self.assertFalse(is_valid)
        self.assertIn("at least 10 characters", error_msg)

    def test_invalid_email_format_rejected(self):
        """Test that an email like 'not-an-email' fails validation immediately."""
        payload = {
            "name": "Alex Smith",
            "email": "not-an-email",  # Malformed email string
            "password": "StrongPassword123!",
            "organization": "La Trobe University"
        }
        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)
        print(f"[Test 2] Email 'not-an-email' -> Valid: {is_valid} | Error: {error_msg}")
        self.assertFalse(is_valid)
        self.assertIn("valid email address", error_msg)

    def test_missing_name_rejected(self):
        """Test that a payload missing a name fails validation."""
        payload = {
            "name": "",  # Empty name
            "email": "alex@latrobe.edu.au",
            "password": "StrongPassword123!",
            "organization": "La Trobe University"
        }
        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)
        print(f"[Test 3] Empty Name -> Valid: {is_valid} | Error: {error_msg}")
        self.assertFalse(is_valid)
        self.assertIn("valid full name", error_msg)

    def test_valid_payload_passes(self):
        """Test that properly formatted data passes through cleanly."""
        payload = {
            "name": "Alex Smith",
            "email": "alex@latrobe.edu.au",
            "password": "StrongPassword123!",
            "organization": "La Trobe University"
        }
        is_valid, cleaned_data, error_msg = validate_registration_payload(payload)
        print(f"[Test 4] Valid registration -> Valid: {is_valid} | Error: '{error_msg}'")
        self.assertTrue(is_valid)
        self.assertEqual(error_msg, "")

if __name__ == '__main__':
    unittest.main()