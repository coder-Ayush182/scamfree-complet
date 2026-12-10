"""
Text Feature Extractor
Extracts NLP features from SMS / WhatsApp / email text for scam classification.
"""
import re
from typing import Dict, Any, List, Tuple

# ─── Keyword banks ─────────────────────────────────────────────────────────

URGENCY_WORDS = [
    "urgent", "immediately", "now", "today", "asap", "hurry", "fast",
    "quick", "limited time", "expire", "expiring", "last chance",
    "24 hour", "48 hour", "deadline", "within", "act now"
]

PRIZE_WORDS = [
    "won", "winner", "prize", "lottery", "lucky", "congratulations",
    "selected", "chosen", "reward", "gift", "bonus", "jackpot",
    "million", "lakh", "crore", "claim your"
]

PAYMENT_WORDS = [
    "pay", "payment", "transfer", "send money", "bank account",
    "upi", "neft", "rtgs", "imps", "paytm", "phonepe", "gpay",
    "google pay", "amazon pay", "deposit", "refund", "cashback",
    "recharge", "wallet", "card number", "cvv", "otp", "pin"
]

IMPERSONATION_WORDS = [
    "rbi", "sbi", "hdfc", "icici", "axis bank", "kotak",
    "income tax", "it department", "police", "cbi", "narcotics",
    "trai", "airtel", "jio", "bsnl", "amazon", "flipkart",
    "irdai", "sebi", "epfo", "pf", "aadhaar", "pan card"
]

THREAT_WORDS = [
    "arrest", "legal action", "court", "warrant", "fdl", "blocked",
    "suspended", "deactivated", "penalty", "fine", "criminal",
    "fraud", "detected", "reported", "terminated", "cancelled"
]

PERSONAL_INFO_REQUEST = [
    "account number", "card number", "cvv", "otp", "pin", "password",
    "aadhar", "aadhaar", "pan number", "dob", "date of birth",
    "mother's name", "security question"
]

URL_PATTERN = re.compile(
    r"(https?://[^\s]+|www\.[^\s]+|bit\.ly/[^\s]+|t\.me/[^\s]+|wa\.me/[^\s]+)"
)
PHONE_PATTERN = re.compile(r"\b(\+91|0)?[6-9]\d{9}\b")
AMOUNT_PATTERN = re.compile(r"₹\s?[\d,]+|rs\.?\s?[\d,]+|\d+\s?(lakh|crore|thousand)", re.IGNORECASE)


def extract_text_features(text: str) -> Dict[str, Any]:
    """Extract features from raw text. Returns dict usable by ML model and explanation engine."""
    text_lower = text.lower()
    features: Dict[str, Any] = {}

    features["text_length"] = len(text)
    features["word_count"] = len(text.split())
    features["char_count"] = len(text)
    features["exclamation_count"] = text.count("!")
    features["question_count"] = text.count("?")
    features["caps_ratio"] = sum(1 for c in text if c.isupper()) / max(len(text), 1)

    # URLs
    urls = URL_PATTERN.findall(text)
    features["has_url"] = int(len(urls) > 0)
    features["url_count"] = len(urls)
    features["has_shortened_url"] = int(
        any(s in text_lower for s in ["bit.ly", "tinyurl", "t.me", "wa.me", "cutt.ly"])
    )
    features["urls_found"] = urls

    # Phone numbers
    phones = PHONE_PATTERN.findall(text)
    features["has_phone"] = int(len(phones) > 0)

    # Amounts
    amounts = AMOUNT_PATTERN.findall(text)
    features["has_amount"] = int(len(amounts) > 0)

    for category, score_category, keywords in (
        ("urgency", "urgency", URGENCY_WORDS),
        ("prize", "prize", PRIZE_WORDS),
        ("payment", "payment", PAYMENT_WORDS),
        ("impersonation", "impersonation", IMPERSONATION_WORDS),
        ("threat", "threat", THREAT_WORDS),
        ("personal_info", "personal_info_request", PERSONAL_INFO_REQUEST),
    ):
        matched = _matched_keywords(text_lower, keywords)
        features[f"matched_{category}"] = matched
        features[f"{score_category}_score"] = round(len(matched) / len(keywords), 4)

    # Scam category guess
    features["scam_category"] = _guess_scam_category(features)

    return features


def features_to_model_vector(features: Dict[str, Any]) -> list:
    """Ordered numeric vector for ML model."""
    return [
        features.get("text_length", 0),
        features.get("word_count", 0),
        features.get("exclamation_count", 0),
        features.get("caps_ratio", 0),
        features.get("has_url", 0),
        features.get("url_count", 0),
        features.get("has_shortened_url", 0),
        features.get("has_phone", 0),
        features.get("has_amount", 0),
        features.get("urgency_score", 0),
        features.get("prize_score", 0),
        features.get("payment_score", 0),
        features.get("impersonation_score", 0),
        features.get("threat_score", 0),
        features.get("personal_info_request_score", 0),
    ]


def _matched_keywords(text: str, keywords: List[str]) -> List[str]:
    return [word for word in keywords if re.search(rf"\b{re.escape(word)}\b", text)]


def _guess_scam_category(features: Dict[str, Any]) -> str:
    scores = {
        "Prize / Lottery Scam": features.get("prize_score", 0),
        "Payment Fraud": features.get("payment_score", 0),
        "Impersonation Scam": features.get("impersonation_score", 0),
        "Threat / Legal Scam": features.get("threat_score", 0),
        "Phishing": features.get("personal_info_request_score", 0),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "Suspicious Message"


def build_flags_and_explanation(features: Dict[str, Any], risk_score: float) -> Tuple[List[str], List[str], str, str]:
    """
    Returns (bad_flags, safe_flags, explanation_text, recommendation).
    Used by the explanation engine.
    """
    bad_flags = list(features.get("sender_flags", []))
    safe_flags = []

    if features.get("urgency_score", 0) > 0:
        bad_flags.append(f"Urgency language detected: {', '.join(features.get('matched_urgency', [])[:3])}")
    if features.get("prize_score", 0) > 0:
        bad_flags.append(f"Prize/lottery claim language: {', '.join(features.get('matched_prize', [])[:3])}")
    if features.get("payment_score", 0) > 0:
        bad_flags.append(f"Payment or money request present")
    if features.get("impersonation_score", 0) > 0:
        bad_flags.append(f"Impersonates official entity: {', '.join(features.get('matched_impersonation', [])[:2])}")
    if features.get("threat_score", 0) > 0:
        bad_flags.append("Contains threatening language (arrest / account block / legal action)")
    if features.get("has_shortened_url"):
        bad_flags.append("Contains a shortened/obscured URL — destination is hidden")
    if features.get("personal_info_request_score", 0) > 0:
        bad_flags.append("Mentions sensitive personal or financial information (OTP, card, Aadhaar, PAN)")

    if not features.get("has_url"):
        safe_flags.append("No external links found")
    if features.get("urgency_score", 0) == 0:
        safe_flags.append("No urgency language")
    if features.get("prize_score", 0) == 0:
        safe_flags.append("No prize/lottery claims")

    # Build explanation
    parts = []
    if bad_flags:
        parts.append("This message was flagged because:")
        for i, f in enumerate(bad_flags, 1):
            parts.append(f"  {i}. {f}")
    else:
        parts.append("No major scam indicators were found in this message.")

    explanation = "\n".join(parts)

    # Recommendation
    if risk_score >= 70:
        rec = (
            "Do NOT click any links, share any OTP/PIN/card details, or make any payments. "
            "Block the sender. If you believe this is impersonating a real institution, "
            "report it at cybercrime.gov.in."
        )
    elif risk_score >= 40:
        rec = (
            "Exercise caution. Verify the sender through official channels before responding. "
            "Do not share personal or financial information."
        )
    else:
        rec = "This message appears safe, but always verify unexpected communication independently."

    return bad_flags, safe_flags, explanation, rec
