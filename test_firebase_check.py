import unittest
from firebase_check import validate, PACKAGE


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.client = dict(project_info=dict(project_id="demo"), client=[dict(
            client_info=dict(android_client_info=dict(package_name=PACKAGE),
                             mobilesdk_app_id="demo"), api_key=[dict(current_key="test")])])

    def test_usb_and_https(self):
        for api in ("http://127.0.0.1:8000", "https://campus.example"):
            validate(self.client, "demo_2027", api, dict(type="service_account",
                     project_id="demo", private_key="test", client_email="test"))

    def test_invalid_configuration(self):
        for api in ("http://campus.example", "https://user@campus.example", "https://host/path"):
            with self.assertRaises(ValueError):
                validate(self.client, "demo_2027", api)
        for client, server in [(dict(private_key="test"), None), (self.client, dict(project_id="other"))]:
            with self.assertRaises(ValueError):
                validate(client, "demo_2027", "https://campus.example", server)
