"""
train_models.py
Run this script once to train and save all ML models.

Usage:
    python train_models.py

Datasets required (place in ./data/):
    - data/sms_spam.csv         (UCI SMS Spam Collection)
    - data/phishing_urls.csv    (PhiUSIIL or ISCX-URL dataset)

The script will also train on synthetic samples if datasets are missing,
so the platform works immediately (replace with real data for production).
"""
import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from xgboost import XGBClassifier

from app.ml.utils.text_features import extract_text_features, features_to_model_vector as text_vector
from app.ml.utils.url_features import InvalidURL, extract_url_features, features_to_model_vector as url_vector
from app.core.config import settings

MODEL_DIR = Path(settings.MODEL_DIR)
DATA_DIR = Path("./data")


# ─── Synthetic training data (fallback) ──────────────────────────────────────

SCAM_MESSAGES = [
    "Congratulations! You have won ₹50,000 in the SBI lucky draw. Call 9876543210 to claim your prize now!",
    "Your HDFC account has been blocked. Update KYC immediately: http://bit.ly/hdfc-kyc",
    "URGENT: Your Aadhaar has been linked to illegal activities. Call CBI officer 9123456789",
    "You are selected for free iPhone 15. Pay only ₹99 shipping. Click: http://free-iphone.xyz/claim",
    "Income Tax refund of ₹12,500 pending. Enter bank details at: http://incometax-refund.site",
    "Dear customer, your electricity will be disconnected tonight. Pay ₹1200 at: paybill-online.xyz",
    "Your PAN card is suspended. Update at http://pan-update.click within 24 hours or face penalty",
    "You won 1 Crore in KBC lottery! To claim call: 9988776655 and pay ₹5000 processing fee",
    "TRAI will deactivate your mobile number. Call 9000011111 immediately to avoid disconnection",
    "Amazon gift card worth ₹5000 waiting. Verify your account: http://amazon-gift.win/verify",
    "Your SBI YONO is disabled. Verify at http://sbi-yono-update.xyz to restore access",
    "Police case registered against your Aadhaar. Call 1800-XXX-XXXX to avoid arrest",
]

SAFE_MESSAGES = [
    "Hi, are you free for lunch tomorrow? Let me know!",
    "Your OTP for login is 847291. Valid for 10 minutes. Do not share with anyone.",
    "Your order #ORD123456 has been shipped. Expected delivery: 3-5 days.",
    "Reminder: Your appointment is scheduled for tomorrow at 3 PM.",
    "Meeting rescheduled to 4 PM. Please update your calendar.",
    "Your electricity bill of ₹1,450 is due on 15th. Pay via official app.",
    "Happy birthday! Hope you have a wonderful day.",
    "The package you ordered has arrived at the delivery hub.",
    "Your monthly statement is ready. Login to netbanking to view.",
    "New message from your doctor: Lab results are ready for pickup.",
]

PHISHING_URLS = [
    "http://secure-paytm-login.xyz/verify",
    "http://hdfc-bank-kyc-update.site/login",
    "http://bit.ly/sbi-online-verify",
    "http://income-tax-refund-2024.win/claim",
    "http://amazon-prize-winner.click/collect",
    "http://192.168.1.1/bank/login",
    "http://paypal-account-verify.top/confirm",
    "http://free-iphone15.online/register",
    "http://sbi.customer-support-online.xyz",
    "http://flipkart-lucky-draw.site/prize",
]

SAFE_URLS = [
    "https://www.sbi.co.in/web/personal-banking",
    "https://www.hdfcbank.com/content/bbp/repositories",
    "https://www.google.com/search?q=weather",
    "https://github.com/anthropics/anthropic-sdk-python",
    "https://docs.python.org/3/library/json.html",
    "https://stackoverflow.com/questions/tagged/python",
    "https://www.amazon.in/gp/cart/view.html",
    "https://mail.google.com/mail/u/0/#inbox",
    "https://www.irctc.co.in/nget/train-search",
    "https://epfindia.gov.in/site_en/index.php",
]


def build_text_dataset():
    """Build labeled text dataset from CSV or synthetic data."""
    csv_path = DATA_DIR / "sms_spam.csv"
    if csv_path.exists():
        print("  Loading SMS Spam dataset from CSV...")
        df = pd.read_csv(csv_path, encoding="latin-1")
        # UCI format: v1=label (ham/spam), v2=text
        col_label = df.columns[0]
        col_text = df.columns[1]
        texts = df[col_text].tolist()
        labels = (df[col_label] == "spam").astype(int).tolist()
    else:
        print("  No CSV found — using synthetic data (replace with real dataset for production)")
        texts = SCAM_MESSAGES + SAFE_MESSAGES
        labels = [1] * len(SCAM_MESSAGES) + [0] * len(SAFE_MESSAGES)

    print(f"  Text samples: {len(texts)} ({sum(labels)} scam, {len(labels)-sum(labels)} safe)")
    X, y = [], []
    for text, label in zip(texts, labels):
        feats = extract_text_features(str(text))
        vec = text_vector(feats)
        X.append(vec)
        y.append(label)
    return np.array(X), np.array(y)


def build_url_dataset():
    """Build labeled URL dataset."""
    csv_path = DATA_DIR / "phishing_urls.csv"
    if csv_path.exists():
        print("  Loading phishing URL dataset from CSV...")
        df = pd.read_csv(csv_path)
        # Adjust column names to match your dataset
        urls = df["url"].tolist()
        labels = df["label"].tolist()  # 1=phishing, 0=safe
    else:
        print("  No CSV found — using synthetic URL data")
        urls = PHISHING_URLS + SAFE_URLS
        labels = [1] * len(PHISHING_URLS) + [0] * len(SAFE_URLS)

    print(f"  URL samples: {len(urls)}")
    X, y = [], []
    for url, label in zip(urls, labels):
        try:
            feats = extract_url_features(str(url))
            vec = url_vector(feats)
            X.append(vec)
            y.append(label)
        except InvalidURL as e:
            print(f"    Skipping {url}: {e}")
    return np.array(X), np.array(y)


def train_classifier(X, y, name: str):
    if len(X) < 10:
        print(f"  Not enough samples for {name}, skipping")
        return None

    classes, counts = np.unique(y, return_counts=True)
    if set(classes) != {0, 1} or min(counts) < 2:
        print(f"  {name} needs at least two samples of each class (labels 0 and 1), skipping")
        return None

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model = XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=42,
    )
    model.fit(X_train, y_train)

    if len(X_test) > 0:
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        print(f"\n  {name} evaluation:")
        print(classification_report(y_test, y_pred, labels=[0, 1], target_names=["Safe", "Scam"], zero_division=0))
        if len(set(y_test)) > 1:
            print(f"  AUC-ROC: {roc_auc_score(y_test, y_proba):.4f}")

    return model


def main():
    print("\nFraDec Model Trainer\n")
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    print("1/2 Building text dataset...")
    X_text, y_text = build_text_dataset()
    model_text = train_classifier(X_text, y_text, "Message/Email classifier")
    if model_text:
        path = MODEL_DIR / "message_classifier.pkl"
        joblib.dump(model_text, path)
        joblib.dump(model_text, MODEL_DIR / "email_classifier.pkl")
        print(f"  Saved to {path}")

    print("\n2/2 Building URL dataset...")
    X_url, y_url = build_url_dataset()
    model_url = train_classifier(X_url, y_url, "URL classifier")
    if model_url:
        path = MODEL_DIR / "url_classifier.pkl"
        joblib.dump(model_url, path)
        print(f"  Saved to {path}")

    print("\nTraining complete. Models saved to:", MODEL_DIR)


if __name__ == "__main__":
    main()
