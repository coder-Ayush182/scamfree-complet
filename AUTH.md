# FraDec account setup

## 1. Set up the server

1. Back up your existing database. From backend/, install requirements.txt in the project's Python environment. For an existing installation that already runs FraDec, install the four new dependencies with `python -m pip install Authlib==1.10.0 itsdangerous==2.2.0 limits==5.8.0 aiosmtplib==5.1.5`.
2. Keep your existing backend/.env. On a fresh installation copy backend/.env.example to backend/.env. Never put secrets in frontend files, VITE_ variables, screenshots or commits. Store production secrets in the host's secret manager.
3. Set the following backend values. Use one canonical address, with no trailing slash. The frontend must proxy /api to FastAPI on the same origin. Vite and the included nginx configuration do this already.

| Variable | Value |
|---|---|
| DATABASE_URL | Keep the existing URL. Local SQLite uses sqlite:///./fradec.db. PostgreSQL uses postgresql://USER:PASSWORD@HOST:5432/DB with URL-encoded credentials. |
| SECRET_KEY | Generate once with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Keep it private and stable across workers. This signs temporary Google state. |
| APP_ORIGIN | http://localhost:5173 for Vite, http://localhost for local Docker, or the exact public HTTPS origin. Open this same address in the browser. |
| ALLOWED_ORIGINS | JSON list of trusted frontend origins, e.g. ["http://localhost:5173"]. Use only your live origin in production. |
| GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET | Web application credentials from step 2. Both are required for Google login. The Gemini API key cannot be used here. |
| SMTP_HOST | Outgoing server from your email provider. |
| SMTP_PORT, SMTP_STARTTLS | 587 and true for STARTTLS. Port 465 automatically uses implicit TLS. For a loopback mail catcher only, use port 1025 and false. |
| SMTP_USER, SMTP_PASSWORD | Provider's SMTP login and SMTP password or app password. Leave both blank only for an unauthenticated local catcher. |
| SMTP_FROM | A verified sender address on your provider. |
| APP_NAME, DEBUG | FraDec and false. |
| ASSISTANT_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL | Leave existing assistant values unchanged. Gemini requires its separate server API key and model ID. |
| OLLAMA_HOST, OLLAMA_MODEL | Only used by the optional local assistant provider. Leave unchanged for Gemini. |
| MODEL_DIR | Local scanner model directory. Default ./app/ml/saved_models. |

The old ALGORITHM and ACCESS_TOKEN_EXPIRE_MINUTES settings are unused. Startup adds auth_grants and google_identities using SQLAlchemy create_all. Existing users and scan rows stay in place. Existing password users can still log in. Old browser JWTs are discarded. New password accounts only become active after verification.

## 2. Configure Google

1. Open [Google Cloud Console](https://console.cloud.google.com/), choose or create a project and open Google Auth Platform.
2. Under Branding, enter FraDec, support email and developer contact. For public deployment add the live domain, home page and privacy policy. Choose External under Audience for public users, or Internal for an eligible organization. During testing add your Google accounts under Test users.
3. Under Data Access select only openid, email and profile. Under Clients choose Create client, then Web application. Name it FraDec. Use separate credentials for production.
4. Under Authorized redirect URIs add the exact applicable entries below. The server handles the authorization code, so JavaScript origins are unnecessary. Do not register the internal FastAPI port.

| Environment | Authorized redirect URI |
|---|---|
| Vite | http://localhost:5173/api/auth/google/callback |
| Local Docker | http://localhost/api/auth/google/callback |
| Example live site | https://fradec.example.com/api/auth/google/callback |

The actual production domain was not supplied. Replace fradec.example.com with the deployed hostname, including www if used. The exact callback is APP_ORIGIN followed by /api/auth/google/callback with no final slash. To print the exact URI after setting APP_ORIGIN run this from backend/:

```sh
python -c "from app.core.config import settings; print(settings.APP_ORIGIN + '/api/auth/google/callback')"
```

5. Save the client, copy its ID and secret to the backend variables and restart FastAPI. For public access publish the consent screen and complete Google's verification steps if requested. See [Google's web server guide](https://developers.google.com/identity/protocols/oauth2/web-server).
6. Test with a new Google account and then sign out and repeat. An existing password account must sign in, open Manage account, re-enter its password and select the same verified Google email to link. Subsequent login uses the Google subject ID.

## 3. Configure email and run

1. Verify your sender with an SMTP provider, create SMTP credentials and fill the five SMTP connection fields and SMTP_FROM above. Check provider delivery logs and spam folders during testing. Missing SMTP configuration disables signup and forgot-password requests. Delivery failures are logged without exposing addresses or tokens.
2. From backend/ run `python -m uvicorn main:app --host 127.0.0.1 --port 8000 --no-access-log`. From frontend/ use Node 22.12+ or 24, run `npm ci` and `npm run dev`. Open http://localhost:5173/login. Use localhost consistently. Secure cookies require HTTPS on a public domain.
3. For Compose create an ignored project-root .env with POSTGRES_PASSWORD (URL-safe random value, or the existing volume's password), POSTGRES_DB (default fradec), and APP_ORIGIN (default http://localhost). Keep backend/.env for auth secrets. Compose overrides DATABASE_URL. Set ASSISTANT_PROVIDER, GEMINI_API_KEY and GEMINI_MODEL in the Compose environment if using Gemini. Run `docker compose up --build`. Use an HTTPS reverse proxy in production, suppress callback query strings in access logs and configure trusted proxy IPs so rate limits receive the real client address.
4. Check /signup and open the verification link within 60 minutes. Select Verify email. The verifying browser signs in automatically and opens the dashboard. A waiting signup tab in the same browser profile can use that session too. Visit /account and sign out. Use /forgot-password and open the single-use link within 20 minutes. Resetting revokes all sessions. Normal sessions end on browser close or after 12 hours. Remember me allows 30 days. Session cookies are Secure, HttpOnly and SameSite=Lax.
5. The built-in limits are per process. Use one API worker or enforce shared limits at the gateway before scaling out. In production monitor SMTP delivery and retry failed deliveries via a fresh user request.

## 4. Repeat tests

From backend/ run `python -m unittest discover -s tests -v`. From frontend/ run `npm run build` then `npx playwright test` with Microsoft Edge installed. The browser fixture uses a temporary SQLite database, loopback port 18123 and intercepted mail. Never deploy the test fixture. The OIDC suite uses local signing keys and a simulated token exchange. Complete the live Google and email checks above with your own credentials.

