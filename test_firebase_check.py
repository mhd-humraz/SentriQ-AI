import unittest
from firebase_check import validate, PACKAGE, APP_ID


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.client = dict(project_info=dict(project_id="sentriq-ai"), client=[dict(
            client_info=dict(android_client_info=dict(package_name=PACKAGE),
                             mobilesdk_app_id=APP_ID), api_key=[dict(current_key="test")])])

    def test_usb_and_https(self):
        for api in ("http://127.0.0.1:8000", "https://campus.example"):
            validate(self.client, "demo_2027", api, dict(type="service_account",
                     project_id="sentriq-ai", private_key="test", client_email="test"))

    def test_invalid_configuration(self):
        for api in ("http://campus.example", "https://user@campus.example", "https://host/path"):
            with self.assertRaises(ValueError):
                validate(self.client, "demo_2027", api)
        for client, server in [(dict(private_key="test"), None), (self.client, dict(project_id="other"))]:
            with self.assertRaises(ValueError):
                validate(client, "demo_2027", "https://campus.example", server)

    def test_reject_unrelated_project(self):
        with self.assertRaisesRegex(ValueError, "sentriq-ai"):
            validate(dict(self.client, project_info=dict(project_id="other")),
                     "demo_2027", "http://127.0.0.1:8000")

    def test_download_and_reuse(self):
        import campus_build
        import json
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        def download(*args, **kwargs):
            self.assertIn(APP_ID, args)
            Path(args[-1]).write_text(json.dumps(self.client))

        with tempfile.TemporaryDirectory() as folder, patch.object(
            campus_build, "CLIENT", Path(folder) / "google-services.json"
        ), patch.object(campus_build, "run", side_effect=download) as cli:
            campus_build.prepare(campus_build.USB, "demo_2027")
            campus_build.prepare(campus_build.USB, "demo_2027")
            cli.assert_called_once()

    def test_reject_wrong_registration(self):
        self.client["client"][0]["client_info"]["mobilesdk_app_id"] = "wrong"
        with self.assertRaises(ValueError):
            validate(self.client, "demo_2027", "https://campus.example")

    def test_sender_only_validates_and_always_releases_app(self):
        import sys
        from unittest.mock import MagicMock, patch
        from firebase_check import verify_sender

        sdk = MagicMock()
        with patch.dict(sys.modules, {"firebase_admin": sdk}):
            for failure in (None, RuntimeError("offline")):
                sdk.reset_mock()
                sdk.messaging.send.side_effect = failure
                if failure:
                    with self.assertRaises(RuntimeError):
                        verify_sender("admin.json", "demo_2027")
                else:
                    verify_sender("admin.json", "demo_2027")
                app = sdk.initialize_app.return_value
                sdk.messaging.send.assert_called_once_with(
                    sdk.messaging.Message.return_value, dry_run=True, app=app)
                sdk.delete_app.assert_called_once_with(app)
