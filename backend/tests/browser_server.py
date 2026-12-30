"""Loopback-only Playwright fixture. Never loaded by the application."""
import os
import secrets
import tempfile
from pathlib import Path
from unittest.mock import patch

import uvicorn
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def run():
    with tempfile.TemporaryDirectory() as folder:
        os.environ.update(DATABASE_URL="sqlite:///" + folder + "/browser.db",
                          APP_ORIGIN="http://localhost:18123", SECRET_KEY=secrets.token_urlsafe(48),
                          GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="", SMTP_HOST="test.invalid",
                          SMTP_FROM="sender@example.com", SMTP_USER="", SMTP_PASSWORD="")
        ocr = Path("C:/Program Files/Tesseract-OCR")
        if ocr.is_dir():
            os.environ["PATH"] = str(ocr) + os.pathsep + os.environ["PATH"]
        from main import app, engine
        dist = Path("../frontend/dist").resolve()
        # Serve the SPA at / just like the frontend proxy in production.
        app.router.routes[:] = [route for route in app.routes if getattr(route, "path", None) != "/"]
        app.mount("/assets", StaticFiles(directory=dist / "assets"))
        app.mount("/examples", StaticFiles(directory=dist / "examples"))
        messages = []

        async def capture(message, **kwargs):
            messages.append(message.get_content().splitlines()[2])

        @app.get("/test-mail")
        def mailbox():
            return messages

        @app.get("/{asset}")
        def asset_or_page(asset: str):
            if asset in {"manifest.webmanifest", "sw.js", "shield.svg", "icon-192.png",
                         "icon-512.png", "maskable-512.png", "apple-touch-icon.png"}:
                return FileResponse(dist / asset, media_type="application/javascript" if asset == "sw.js" else None)
            return FileResponse(dist / "index.html")

        @app.get("/{path:path}")
        def spa(path: str):
            return FileResponse(dist / "index.html")

        with patch("app.services.mail.aiosmtplib.send", capture):
            uvicorn.run(app, host="127.0.0.1", port=18123, access_log=False)
        engine.dispose()


if __name__ == "__main__":
    run()

