from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from time import time

from joserfc import jwt
from joserfc.jwk import RSAKey
from sqlalchemy.orm import Session
from pydantic import SecretStr

import test_api
from app.api.routes.auth import cfg, google
from app.models.auth import Grant
from app.models.user import User
from app.core.security import COOKIE


class AuthTests(test_api.unittest.TestCase):
    setUp = test_api.ApiTests.setUp
    request = test_api.ApiTests.request
    login = {"email": "person@example.com", "password": "example-password"}

    def post(self, path, payload, expected=200):
        return self.request("POST", "/api/auth/" + path, expected, json=payload)

    def create(self):
        self.post("register", dict(self.login, confirm_password=self.login["password"], full_name="Person"))
        self.post("verify", {"token": self.mail.call_args.args[2]})
        self.post("logout", {})

    def test_verification_does_not_replace_an_existing_session(self):
        self.create()
        self.post("register", dict(self.login, email="other@example.com",
                                   confirm_password=self.login["password"], full_name="Other"))
        link = {"token": self.mail.call_args.args[2]}
        self.post("token", self.login)
        self.post("verify", link, 409)
        self.assertEqual(self.request("GET", "/api/auth/me", 200)["email"], self.login["email"])
        self.post("logout", {})
        self.assertEqual(self.post("verify", link)["email"], "other@example.com")
        self.assertEqual(self.request("GET", "/api/auth/me", 200)["email"], "other@example.com")

    def test_sessions_and_recovery(self):
        self.request("GET", "/api/auth/account", 401)
        self.request("POST", "/api/auth/token", 403, json=self.login, headers={"Origin": "https://other.example"})
        self.create()
        r = self.client.post("/api/auth/token", json=dict(self.login, remember=True))
        for flag in ("HttpOnly", "Secure", "SameSite=lax", "Max-Age=2592000"):
            self.assertIn(flag, r.headers["set-cookie"])
        cookie = self.client.cookies[COOKIE]
        self.request("GET", "/api/auth/account", 200)
        self.post("logout", {})
        self.request("GET", "/api/auth/me", 401, headers={"Cookie": f"{COOKIE}={cookie}"})
        self.post("token", self.login)
        unknown = self.post("forgot", {"email": "absent@example.com"})
        self.assertEqual(unknown, self.post("forgot", self.login))
        reset = dict(token=self.mail.call_args.args[2], password="replacement", confirm_password="replacement")
        with Session(self.engine) as db:
            db.query(Grant).filter_by(purpose="reset").update({"expires": 0})
            db.commit()
        self.post("reset", reset, 400)
        self.post("forgot", self.login)
        reset["token"] = self.mail.call_args.args[2]
        self.post("reset", reset)
        self.post("reset", reset, 400)
        self.request("GET", "/api/auth/me", 401)
        self.post("token", self.login, 401)
        self.post("token", dict(self.login, password="replacement"))

    def test_expired_session_and_account_switch(self):
        self.assertIsNone(self.request("GET", "/api/auth/session", 200))
        self.request("POST", "/api/assistant/chat", 401, json={"message": "Hello"})
        self.create()
        user = self.post("token", self.login)
        self.assertEqual(self.request("GET", "/api/auth/session", 200), user)
        self.request("POST", "/api/analyze/message", 401, json={"text": "Hi"},
                     headers={"X-FraDec-Account": str(user["id"] + 1)})
        cookie = self.client.cookies[COOKIE]
        self.post("logout", {})
        for headers in ({"Cookie": f"{COOKIE}={cookie}"}, {"X-FraDec-Account": str(user["id"])}):
            self.request("POST", "/api/analyze/message", 401, json={"text": "Hi"}, headers=headers)
        self.request("POST", "/api/analyze/url", 200, json={"url": "https://example.com"})

    def test_limit(self):
        for _ in range(6):
            self.post("forgot", self.login)
        self.post("forgot", self.login, 429)

    def test_google_oidc(self):
        self.create()
        issuer = "https://accounts.google.com"
        key = RSAKey.generate_key(2048, parameters={"kid": "test"})
        metadata = dict(issuer=issuer, authorization_endpoint=issuer+"/auth",
                        token_endpoint=issuer+"/token", jwks={"keys": [key.as_dict(private=False)]},
                        id_token_signing_alg_values_supported=["RS256"])
        self.enterContext(patch.object(cfg, "GOOGLE_CLIENT_ID", "client"))
        self.enterContext(patch.object(cfg, "GOOGLE_CLIENT_SECRET", SecretStr("test")))
        self.enterContext(patch.object(google, "client_id", "client"))
        self.enterContext(patch.object(google, "load_server_metadata", return_value=metadata))
        self.enterContext(patch.object(google, "server_metadata", metadata))

        def flow(email, sub, link=False, valid=True, picture=None):
            start = self.post("google", {"link": link, "password": self.login["password"]})
            query = parse_qs(urlsplit(start["url"]).query)
            self.assertEqual(query["code_challenge_method"], ["S256"])
            claims = dict(iss=issuer, aud="client", sub=sub, email=email, email_verified=True,
                          iat=int(time()), exp=int(time())+120, nonce=query["nonce"][0] if valid else "bad")
            if picture:
                claims["picture"] = picture
            signed = jwt.encode({"alg": "RS256", "kid": "test"}, claims, key)
            with patch.object(google, "fetch_access_token", return_value={"id_token": signed}):
                r = self.client.get("/api/auth/google/callback", params={"code":"test","state":query["state"][0]},
                                    follow_redirects=False)
            return r.headers["location"]

        def cancel(state):
            return self.client.get("/api/auth/google/callback",
                params={"state": state, "error": "access_denied"}, follow_redirects=False).headers["location"]

        def start_state(**data):
            return parse_qs(urlsplit(self.post("google", data)["url"]).query)["state"][0]

        old = start_state()
        current = start_state()
        self.assertEqual(cancel(old), "/login?error=expired")
        self.assertEqual(cancel(current), "/login?error=cancelled")
        self.assertEqual(cancel(current), "/login?error=expired")
        self.assertEqual(flow("new@example.com", "fresh", valid=False), "/login?error=google")
        picture = "https://lh3.googleusercontent.com/a/example"
        self.assertEqual(flow("new@example.com", "fresh", picture=picture), "/")
        self.assertEqual(self.request("GET", "/api/auth/session", 200)["picture"], picture)
        self.post("logout", {})
        self.assertEqual(flow("new@example.com", "fresh", picture=picture+"2"), "/")
        self.assertEqual(self.request("GET", "/api/auth/me", 200)["picture"], picture+"2")
        self.post("logout", {})
        self.assertEqual(flow(self.login["email"], "existing"), "/login?error=link")
        self.post("token", self.login)
        self.post("google", {"link": True, "password": "wrong"}, 401)
        self.assertEqual(cancel(start_state(link=True, password=self.login["password"])), "/account?error=cancelled")
        self.assertEqual(flow("other@example.com", "other", True), "/account?error=mismatch")
        self.assertEqual(flow(self.login["email"], "existing", True), "/account")
        self.post("logout", {})
        self.assertEqual(flow(self.login["email"], "existing"), "/")
        with Session(self.engine) as db:
            self.assertEqual(db.query(User).count(), 2)

