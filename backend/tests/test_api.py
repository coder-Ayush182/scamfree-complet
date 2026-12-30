from io import BytesIO
import unittest
from unittest.mock import AsyncMock, patch

import cv2
import httpx
import ollama
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import get_db
from app.core.config import settings
from main import app


def qr_png(value):
    image = cv2.QRCodeEncoder_create().encode(value)
    image = cv2.resize(image, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.imencode(".png", image)[1].tobytes()


class ApiTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        self.addCleanup(engine.dispose)

        def test_db():
            with Session(engine) as session:
                yield session

        app.dependency_overrides[get_db] = test_db
        self.addCleanup(app.dependency_overrides.pop, get_db)
        self.enterContext(patch("main.engine", engine))
        self.enterContext(patch("app.ml.model_manager.model_manager.load_all"))
        self.enterContext(patch.object(settings, "ASSISTANT_PROVIDER", "ollama"))
        self.engine = engine
        self.enterContext(patch.object(settings, "SMTP_HOST", "smtp.example.com"))
        self.enterContext(patch.object(settings, "SMTP_FROM", "test@example.com"))
        self.mail = self.enterContext(patch("app.api.routes.auth.send_link", new_callable=AsyncMock))
        from app.api.routes.auth import limiter
        limiter.storage.reset()
        self.client = self.enterContext(TestClient(app, base_url="https://testserver",
            headers={"Origin": settings.APP_ORIGIN, "X-FraDec-Request": "1"}))

    def request(self, method, path, expected, **kwargs):
        response = self.client.request(method, path, **kwargs)
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def test_anonymous_scans_and_invalid_inputs(self):
        for kind, payload in [
            ("message", {"text": "Hello"}),
            ("url", {"url": "HTTPS://example.com"}),
            ("email", {"sender": "alice@example.com", "body": "Hello"}),
            ("upi", {"upi_id": "recipient@ybl"}),
        ]:
            with self.subTest(kind=kind):
                result = self.request("POST", f"/api/analyze/{kind}", 200, json=payload)
                self.assertEqual(result["input_type"], kind)
        for url in ("http://[", "mailto:user@example.com"):
            self.request("POST", "/api/analyze/url", 400, json={"url": url})
        self.request("POST", "/api/analyze/email", 400, json={"sender": " ", "body": "Hello"})
        self.request("POST", "/api/analyze/upi", 400, json={"upi_id": "upi://["})
        self.request(
            "POST", "/api/analyze/upi", 422,
            content='{"upi_id":"recipient@ybl","amount":1e1000}',
            headers={"Content-Type": "application/json"},
        )
        self.request(
            "POST", "/api/analyze/message", 401, json={"text": "Hello"},
            headers={"Authorization": "Bearer invalid-token"},
        )

    def test_auth_and_image_scan_history(self):
        credentials = {"email": "test@example.com", "password": "test-password"}
        signup = dict(credentials, full_name="Test", confirm_password=credentials["password"])
        self.request("POST", "/api/auth/register", 200, json=signup)
        token = self.mail.call_args.args[2]
        self.request("GET", "/api/dashboard/stats", 401)
        self.request("POST", "/api/auth/token", 401, json=credentials)
        verified = self.request("POST", "/api/auth/verify", 200, json={"token": token})
        self.assertEqual(verified["email"], credentials["email"])
        self.assertEqual(self.request("GET", "/api/auth/me", 200), verified)
        self.request("GET", "/api/dashboard/stats", 200)
        self.request("POST", "/api/auth/logout", 200)
        self.request("POST", "/api/auth/verify", 400, json={"token": token})
        self.request("GET", "/api/dashboard/stats", 401)
        self.request("POST", "/api/auth/register", 422, json=dict(signup, password="test\x00password"))
        self.request("POST", "/api/auth/token", 401, json=dict(credentials, password="wrong"))
        self.request("POST", "/api/auth/token", 200, json=credentials)
        headers = {}
        self.request("GET", "/api/auth/me", 200, headers=headers)
        self.request(
            "POST", "/api/analyze/screenshot", 422,
            files={"file": ("invalid.png", b"invalid", "image/png")}, headers=headers,
        )
        image = BytesIO()
        Image.new("L", (100, 100)).save(image, format="PNG")
        with (
            patch("app.services.ocr_service._easyocr_extract", return_value="Hello"),
            patch("app.services.ocr_service._tesseract_extract", return_value=None),
        ):
            screenshot = self.request(
                "POST", "/api/analyze/screenshot", 200,
                files={"file": ("image.png", image.getvalue(), "image/png")}, headers=headers,
            )
        self.assertEqual(screenshot["input_type"], "screenshot")
        self.assertEqual(screenshot["ocr_text"], "Hello")
        self.request(
            "POST", "/api/analyze/qr", 413,
            files={"file": ("large.png", b"x" * (10 * 1024 * 1024 + 1), "image/png")},
        )

        for value in [
            "upi://pay?pa=merchant@okicici&am=12",
            "upi://collect?pa=refund@ybl&am=5000",
            "https://example.com",
            "Hello",
        ]:
            with self.subTest(qr=value):
                result = self.request(
                    "POST", "/api/analyze/qr", 200,
                    files={"file": ("qr.png", qr_png(value), "image/png")}, headers=headers,
                )
                self.assertEqual(result["input_type"], "qr")
                self.assertEqual(result["decoded_value"], value)
                if value.startswith("upi://"):
                    self.assertEqual(result["features"]["is_collect_request"], "collect" in value)

        stats = self.request("GET", "/api/dashboard/stats", 200, headers=headers)
        self.assertEqual(stats["by_type"], {"qr": 4, "screenshot": 1})
        self.assertEqual(stats["most_common_scam_type"], "qr")
        recent = self.request("GET", "/api/dashboard/recent", 200, headers=headers)
        self.assertEqual(len(recent), 5)
        self.assertTrue(all(scan["created_at"].endswith("Z") for scan in recent))
        self.assertEqual(len(self.request("GET", "/api/dashboard/trend?months=1", 200, headers=headers)), 1)

    def test_upi_link_direction_and_validation(self):
        for action, selection in [("pay", "collect"), ("collect", "pay")]:
            with self.subTest(action=action):
                result = self.request("POST", "/api/analyze/upi", 200, json={
                    "upi_id": f"upi://{action}?pa=recipient@ybl&am=240",
                    "request_type": selection,
                })
                self.assertEqual(result["features"]["is_collect_request"], action == "collect")
                self.assertEqual(result["features"]["amount"], 240)
        for invalid in ["upi://pay?am=12", "upi://pay?pa=recipient@ybl&am=invalid", "upi://unknown?pa=recipient@ybl"]:
            self.request("POST", "/api/analyze/upi", 400, json={"upi_id": invalid})

    def test_rule_based_message_signals(self):
        warning = self.request("POST", "/api/analyze/message", 200, json={
            "text": "URGENT: Your bank account is blocked. Update your KYC at http://bank-kyc-verify.invalid and enter the OTP within 30 minutes.",
        })
        self.assertEqual(warning["risk_label"], "medium")
        routine = self.request("POST", "/api/analyze/message", 200, json={
            "text": "Your shopping order has been shipped.",
        })
        self.assertEqual(routine["risk_label"], "safe")
        self.assertEqual(routine["flags"], [])

    def sign_in_for_chat(self):
        self.request("POST", "/api/auth/register", 200, json={
            "full_name": "Test", "email": "chat@example.com",
            "password": "example-password", "confirm_password": "example-password",
        })
        self.request("POST", "/api/auth/verify", 200, json={"token": self.mail.call_args.args[2]})

    def test_assistant_response_and_unavailable_service(self):
        self.sign_in_for_chat()
        with patch("app.api.routes.assistant.client.chat", new=AsyncMock(
            return_value={"message": {"content": "Expected reply"}},
        )):
            result = self.request("POST", "/api/assistant/chat", 200, json={"message": "Hello"})
            self.assertEqual(result["reply"], "Expected reply")
        with patch("app.api.routes.assistant.client.chat", new=AsyncMock(
            side_effect=ConnectionError("Offline"),
        )):
            error = self.request("POST", "/api/assistant/chat", 502, json={"message": "Hello"})
            self.assertIn("Start Ollama", error["detail"])

    def test_assistant_distinguishes_missing_model_timeout_and_empty_reply(self):
        self.sign_in_for_chat()
        for failure, status, hint in [
            (ollama.ResponseError("Missing model", 404), 502, "ollama pull"),
            (httpx.ReadTimeout("Timeout"), 504, "too long"),
        ]:
            with self.subTest(hint=hint), patch(
                "app.api.routes.assistant.client.chat", new=AsyncMock(side_effect=failure)
            ):
                error = self.request("POST", "/api/assistant/chat", status, json={"message": "Hello"})
                self.assertIn(hint, error["detail"])
        with patch("app.api.routes.assistant.client.chat", new=AsyncMock(
            return_value={"message": {"content": "  "}},
        )):
            error = self.request("POST", "/api/assistant/chat", 502, json={"message": "Hello"})
            self.assertIn("empty reply", error["detail"])

    def test_gemini_assistant_provider(self):
        self.sign_in_for_chat()
        original_client = httpx.AsyncClient

        def generate(request):
            self.assertEqual(request.url.host, "generativelanguage.googleapis.com")
            self.assertEqual(request.url.path, f"/v1beta/models/{settings.GEMINI_MODEL}:generateContent")
            self.assertEqual(request.headers["x-goog-api-key"], "test-key")
            self.assertIn(b"systemInstruction", request.content)
            self.assertIn(b"How can I spot a scam?", request.content)
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [
                {"text": "Hidden reasoning", "thought": True},
                {"text": "Check the sender."},
            ]}}]})

        with patch.object(settings, "ASSISTANT_PROVIDER", "gemini"):
            config = self.request("GET", "/api/assistant/config", 200)
            self.assertEqual(config, {"provider": "gemini"})
            with patch.object(settings, "GEMINI_API_KEY", SecretStr("")):
                self.request("POST", "/api/assistant/chat", 503, json={"message": "Hello"})
            with (
                patch.object(settings, "GEMINI_API_KEY", SecretStr("test-key")),
                patch("app.api.routes.assistant.httpx.AsyncClient", return_value=original_client(
                    transport=httpx.MockTransport(generate)
                )),
            ):
                result = self.request("POST", "/api/assistant/chat", 200, json={"message": "How can I spot a scam?"})
                self.assertEqual(result, {"reply": "Check the sender."})
            with (
                patch.object(settings, "GEMINI_API_KEY", SecretStr("test-key")),
                patch("app.api.routes.assistant.httpx.AsyncClient", return_value=original_client(
                    transport=httpx.MockTransport(lambda _: httpx.Response(200, json={"candidates": {"unexpected": True}}))
                )),
            ):
                error = self.request("POST", "/api/assistant/chat", 502, json={"message": "Hello"})
                self.assertIn("unreadable response", error["detail"])
