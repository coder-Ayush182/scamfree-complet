# 🛡️ FraDec — AI-Powered Unified Scam Detection Platform

> Protect users from SMS scams, phishing URLs, fake emails, UPI fraud, malicious QR codes, and more — with AI-powered risk scores and plain-language explanations.

---

## Table of Contents
1. [Features](#features)
2. [Architecture](#architecture)
3. [Quick Start (Local)](#quick-start-local)
4. [Quick Start (Docker)](#quick-start-docker)
5. [Training the ML Models](#training-the-ml-models)
6. [API Reference](#api-reference)
7. [Browser Extension](#browser-extension)
8. [Project Structure](#project-structure)
9. [Datasets](#datasets)
10. [Roadmap](#roadmap)
11. [Contributing](#contributing)

---

## Features

| Module | What it detects |
|--------|----------------|
| 📱 **Message Scanner** | SMS, WhatsApp, Telegram — prize scams, urgent payment requests, impersonation |
| 🔗 **URL Checker** | Phishing sites, domain spoofing, suspicious TLDs, URL shorteners |
| 📧 **Email Analyzer** | Spoofed senders, BEC attacks, fake bank alerts, lookalike domains |
| 📸 **Screenshot OCR** | Extracts text from images using EasyOCR, then runs full analysis |
| 📷 **QR Code Scanner** | Decodes QR → checks destination URL or UPI payment data |
| 💳 **UPI Fraud Detector** | Collect-request scams, fake refunds, payment direction warnings |
| 🤖 **AI Assistant** | Scam advice powered by local Ollama or Google Gemini |
| 📊 **Dashboard** | Scan history, monthly trends, scam-type breakdown charts |
| 🌐 **Browser Extension** | Real-time URL checking while you browse (Chrome/Edge) |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     React Frontend                       │
│         (Vite + Tailwind + Recharts + Zustand)          │
└──────────────────┬──────────────────────────────────────┘
                   │ HTTP / REST
┌──────────────────▼──────────────────────────────────────┐
│                  FastAPI Backend                         │
│   /api/analyze/{message,url,email,screenshot,qr,upi}    │
│   /api/dashboard/{stats,trend,recent}                   │
│   /api/auth/{register,token,me}                         │
└──────┬─────────────────────┬────────────────────────────┘
       │                     │
┌──────▼──────┐    ┌─────────▼────────────────────────────┐
│ PostgreSQL  │    │         ML Pipeline                  │
│ (scan logs) │    │  Text features → XGBoost classifier  │
└─────────────┘    │  URL features  → XGBoost classifier  │
                   │  OCR (EasyOCR + OpenCV)               │
                   │  QR decode (pyzbar)                   │
                   │  Explanation engine                   │
                   └──────────────────────────────────────┘
```

---

## Quick Start (Local)

### Prerequisites
- Python 3.11 or 3.12
- Node.js 20+
- PostgreSQL 14+
- Ollama or a Gemini API key for the optional AI Assistant
- Tesseract on `PATH` for the optional OCR fallback

### 1. Backend

```bash
cd backend

# Copy and configure environment
cp .env.example .env
# Edit .env to configure DATABASE_URL and SECRET_KEY.

# Install dependencies
pip install -r requirements.txt

# Create database tables and start server
uvicorn main:app --reload --port 8000
```

The API will be live at `http://localhost:8000`.
Interactive docs: `http://localhost:8000/docs`

The AI Assistant uses Ollama by default. Start Ollama and run `ollama pull llama3.2:3b`.
Set `OLLAMA_HOST` and `OLLAMA_MODEL` if your Ollama setup uses different values.

To switch to Gemini, create a key in [Google AI Studio](https://aistudio.google.com/api-keys),
then add these settings to your existing `backend/.env` and restart FastAPI:

```dotenv
ASSISTANT_PROVIDER=gemini
GEMINI_API_KEY=your_google_ai_studio_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Keep the key in the backend environment. In Gemini mode, assistant chat messages go
to Google. Set `ASSISTANT_PROVIDER=ollama` and restart FastAPI to switch back.

### Start frontend and backend together

After completing the backend setup and installing frontend dependencies, run this
from the project root:

```bash
npm run dev
```

This starts FastAPI on `http://localhost:8000` and Vite on
`http://localhost:5173` in the same terminal. Start PostgreSQL first if configured. SQLite requires no separate server.
The backend uses `backend/.venv` when it exists; otherwise it falls back to the
system Python. Set `PYTHON` to override the Python executable.

### 2. Train ML Models (first run)

```bash
cd backend

# Optional: add real datasets to ./data/
#   data/sms_spam.csv      (UCI SMS Spam Collection)
#   data/phishing_urls.csv (PhiUSIIL dataset)

python train_models.py
# Without datasets, trains on built-in synthetic samples (works immediately)
# Replace with real data for production accuracy
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
# → http://localhost:5173
```

---

## Authentication

Follow [FraDec account setup](AUTH.md) before startup for session keys, email, Google OAuth, callbacks and tests. Use the configured origin exactly.

## Quick Start (Docker)

New installations use the `fradec` database. To reuse an existing PostgreSQL volume, set `POSTGRES_DB` to its current database name in the project root `.env` file before starting Compose. For local FastAPI installations, keep `DATABASE_URL` pointed at your existing database in `backend/.env`.

```bash
# Set POSTGRES_PASSWORD in the ignored root .env and SECRET_KEY in backend/.env first
docker compose up --build

# Train models inside the container (first run)
docker compose exec backend python train_models.py
docker compose restart backend
```

- Frontend: `http://localhost`
- API docs: `http://localhost:8000/docs`

The Docker backend uses `http://host.docker.internal:11434` for Ollama by
default. If you use Ollama, configure it to accept connections from the backend or
set `OLLAMA_HOST` to a reachable instance. For Gemini, set the three Gemini
configuration values shown above in the project root `.env` or the Compose shell
environment before running `docker compose up --build`.

---

## Training the ML Models

FraDec works out of the box with rule-based scoring. For production ML accuracy:

### Datasets

| Dataset | Use | Download |
|---------|-----|----------|
| UCI SMS Spam Collection | Message classification | [Kaggle](https://www.kaggle.com/datasets/uciml/sms-spam-collection-dataset) |
| PhiUSIIL Phishing URL | URL classification | [Kaggle](https://www.kaggle.com/datasets/shashwatwork/phiusiil-phishing-url-dataset) |
| ISCX-URL 2016 | URL classification (alternative) | [UNB](https://www.unb.ca/cic/datasets/url-2016.html) |
| CEAS 2008 | Email spam | [CEAS](http://www.ceas.cc/2008/) |

### Steps

```bash
# Place CSVs in backend/data/
mkdir -p backend/data
# sms_spam.csv columns: v1 (ham/spam), v2 (text)
# phishing_urls.csv columns: url, label (1=phishing, 0=safe)

cd backend
python train_models.py
# Models saved to app/ml/saved_models/
```

---

## API Reference

### Analyze Message
```http
POST /api/analyze/message
Content-Type: application/json

{ "text": "Congratulations! You won ₹50,000...", "source": "sms" }
```

### Analyze URL
```http
POST /api/analyze/url
{ "url": "https://secure-paytm-login.xyz" }
```

### Analyze Email
```http
POST /api/analyze/email
{ "sender": "support@hdfc-bank.net", "subject": "Urgent KYC", "body": "..." }
```

### Analyze Screenshot
```http
POST /api/analyze/screenshot
Content-Type: multipart/form-data
file: <image file>
```

### Analyze QR Code
```http
POST /api/analyze/qr
Content-Type: multipart/form-data
file: <QR code image>
```

### Analyze UPI
```http
POST /api/analyze/upi
{ "upi_id": "refund2024@ybl", "amount": 5000, "request_type": "collect", "request_text": "..." }
```

### Response Format (all endpoints)
```json
{
  "scan_id": 42,
  "input_type": "message",
  "risk_score": 92.5,
  "risk_label": "critical",
  "risk_percent": "93%",
  "flags": ["Urgency language detected", "Shortened URL present"],
  "safe_flags": [],
  "explanation": "This message was flagged because:\n  1. Urgency language...",
  "recommendation": "Do NOT click any links...",
  "features": { "scam_category": "Prize / Lottery Scam" }
}
```

---

## Browser Extension

### Install (Chrome / Edge)

1. Go to `chrome://extensions`
2. Enable **Developer mode** (top right)
3. Click **Load unpacked**
4. Select the `browser-extension/` folder

### Features
- 🔴 Red badge → high risk page
- 🟡 Yellow badge → medium risk
- 🟢 Green badge → safe
- Click the extension icon for a detailed report
- Injects a warning banner on high-risk pages

---

## Project Structure

```
fradec/
├── backend/
│   ├── main.py                      # FastAPI entry point
│   ├── requirements.txt
│   ├── train_models.py              # ML training script
│   ├── Dockerfile
│   └── app/
│       ├── api/routes/
│       │   ├── analyze.py           # All 6 analysis endpoints
│       │   ├── auth.py              # Session and Google auth
│       │   └── dashboard.py        # Stats + trend + recent
│       ├── core/
│       │   ├── config.py            # Settings (pydantic-settings)
│       │   ├── database.py          # SQLAlchemy setup
│       │   └── security.py         # Secure cookies and bcrypt
│       ├── models/
│       │   ├── user.py              # User ORM model
│       │   └── scan.py              # Scan ORM model
│       ├── schemas/schemas.py       # Pydantic request/response schemas
│       ├── services/
│       │   ├── analysis_service.py  # Core orchestration (all 7 modules)
│       │   └── ocr_service.py       # EasyOCR + QR decode
│       └── ml/
│           ├── model_manager.py     # Loads + serves models
│           └── utils/
│               ├── text_features.py # NLP feature extraction
│               └── url_features.py  # URL feature extraction
│
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx                  # Router
│   │   ├── index.css                # Tailwind + custom classes
│   │   ├── components/
│   │   │   ├── Layout.tsx           # Sidebar + nav
│   │   │   └── ui/ResultCard.tsx    # RiskBadge, ScoreBar, ResultCard
│   │   ├── pages/
│   │   │   ├── DashboardPage.tsx
│   │   │   ├── MessagePage.tsx
│   │   │   ├── URLPage.tsx
│   │   │   ├── EmailPage.tsx
│   │   │   ├── ScreenshotPage.tsx
│   │   │   ├── QRPage.tsx
│   │   │   ├── UPIPage.tsx
│   │   │   ├── AssistantPage.tsx    # AI assistant chat
│   │   │   └── LoginPage.tsx
│   │   ├── store/useStore.ts        # Zustand state
│   │   └── utils/api.ts             # Axios client + API functions
│   ├── Dockerfile
│   └── nginx.conf
│
├── browser-extension/
│   ├── manifest.json                # Manifest V3
│   ├── background.js                # Service worker + badge
│   ├── content.js                   # Warning banner injection
│   └── popup.html / popup.js        # Extension popup UI
│
└── docker-compose.yml
```

---

## Datasets

For best accuracy, supplement with India-specific scam data:

- **SMS**: Collect Indian scam SMS samples from [ScamAdviser](https://www.scamadviser.com) or community reports
- **UPI**: NPCI publishes fraud statistics; Indian CERT-In advisories have sample phishing content
- **Phishing URLs**: Add `.in` domain phishing URLs from PhishTank filtered for India

---

## Roadmap

- [ ] Hindi/regional language support (MuRIL model)
- [ ] Mobile app (React Native + Expo)
- [ ] Voice call scam detector (Whisper transcription)
- [ ] Browser extension auto-submission of new phishing URLs
- [ ] Real-time WebSocket alerts
- [ ] Admin panel for model retraining
- [ ] CERT-In threat feed integration
- [ ] Bulk CSV scan API

---

## Contributing

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/hindi-support`
3. Commit your changes
4. Open a PR

**Reporting scams**: cybercrime.gov.in | National Cybercrime Helpline: **1930**

---

## License

MIT — free to use, modify, and deploy.
