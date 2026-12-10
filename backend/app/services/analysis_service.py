"""
Analysis Service
Orchestrates feature extraction, ML inference, and explanation generation
for all 7 detection modules.
"""
from math import isfinite
from typing import Optional, Dict, List, Tuple
from urllib.parse import parse_qsl, urlsplit
from sqlalchemy.orm import Session

from app.ml.model_manager import model_manager
from app.ml.utils.text_features import (
    extract_text_features,
    features_to_model_vector as text_vector,
    build_flags_and_explanation,
)
from app.ml.utils.url_features import (
    extract_url_features,
    features_to_model_vector as url_vector,
)
from app.models.scan import Scan, InputType, RiskLabel
from app.schemas.schemas import AnalysisResult


class InvalidUPI(ValueError):
    pass


# ─── Risk label helper ───────────────────────────────────────────────────────

def score_to_label(score: float) -> RiskLabel:
    if score >= 85:
        return RiskLabel.critical
    elif score >= 65:
        return RiskLabel.high
    elif score >= 40:
        return RiskLabel.medium
    elif score >= 15:
        return RiskLabel.low
    return RiskLabel.safe


def _persist_scan(
    db: Session,
    user_id: Optional[int],
    input_type: InputType,
    raw_input: str,
    score: float,
    label: RiskLabel,
    flags: List[str],
    explanation: str,
    features: Dict,
    ocr_text: Optional[str] = None,
    decoded_value: Optional[str] = None,
) -> int:
    scan = Scan(
        user_id=user_id,
        input_type=input_type,
        raw_input=raw_input[:2000],  # trim long inputs
        risk_score=score,
        risk_label=label,
        flags=flags,
        explanation=explanation,
        features={k: v for k, v in features.items() if isinstance(v, (int, float, str, bool, list))},
        ocr_text=ocr_text,
        decoded_value=decoded_value,
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)
    return scan.id


# ─── Module 1: Message Analysis ──────────────────────────────────────────────

def analyze_message(
    text: str,
    db: Session,
    user_id: Optional[int] = None,
    *,
    input_type: InputType = InputType.message,
) -> AnalysisResult:
    features = extract_text_features(text)
    vec = text_vector(features)
    score = model_manager.predict_message(vec)
    label = score_to_label(score)
    bad_flags, safe_flags, explanation, recommendation = build_flags_and_explanation(features, score)

    ocr_text = text if input_type == InputType.screenshot else None
    decoded_value = text if input_type == InputType.qr else None
    scan_id = _persist_scan(
        db, user_id, input_type, text, score, label,
        bad_flags, explanation, features, ocr_text=ocr_text, decoded_value=decoded_value
    )

    return AnalysisResult(
        scan_id=scan_id,
        input_type=input_type,
        risk_score=score,
        risk_label=label,
        risk_percent=f"{score:.0f}%",
        flags=bad_flags,
        safe_flags=safe_flags,
        explanation=explanation,
        recommendation=recommendation,
        ocr_text=ocr_text,
        decoded_value=decoded_value,
        features={
            "scam_category": features.get("scam_category"),
            "urls_found": features.get("urls_found", []),
            "has_shortened_url": features.get("has_shortened_url"),
            "has_amount": features.get("has_amount"),
        },
    )


# ─── Module 2: URL Analysis ──────────────────────────────────────────────────

def analyze_url(
    url: str,
    db: Session,
    user_id: Optional[int] = None,
    *,
    input_type: InputType = InputType.url,
) -> AnalysisResult:
    features = extract_url_features(url)
    vec = url_vector(features)
    score = model_manager.predict_url(vec)
    label = score_to_label(score)

    bad_flags, safe_flags = _build_url_flags(features)
    explanation = _build_url_explanation(features, bad_flags)
    recommendation = _url_recommendation(score)

    decoded_value = url if input_type == InputType.qr else None
    scan_id = _persist_scan(
        db, user_id, input_type, url, score, label,
        bad_flags, explanation, features, decoded_value=decoded_value
    )

    return AnalysisResult(
        scan_id=scan_id,
        input_type=input_type,
        risk_score=score,
        risk_label=label,
        risk_percent=f"{score:.0f}%",
        flags=bad_flags,
        safe_flags=safe_flags,
        explanation=explanation,
        recommendation=recommendation,
        decoded_value=decoded_value,
        features={
            "domain": features.get("domain"),
            "tld": features.get("tld"),
            "has_https": features.get("has_https"),
            "domain_age_days": features.get("domain_age_days"),
            "is_shortened": features.get("is_shortened"),
            "matched_keywords": features.get("matched_keywords", []),
        },
    )


def _build_url_flags(features: Dict) -> Tuple[List[str], List[str]]:
    bad, safe = [], []
    if not features.get("has_https"):
        bad.append("No HTTPS — connection is not encrypted")
    if features.get("suspicious_tld"):
        bad.append(f"Suspicious TLD (.{features.get('tld')}) — commonly used in phishing")
    if features.get("is_shortened"):
        bad.append("URL shortener used — true destination is hidden")
    if features.get("is_ip_url"):
        bad.append("URL uses a raw IP address instead of a domain name")
    kw = features.get("matched_keywords", [])
    if kw:
        bad.append(f"Phishing keywords in URL: {', '.join(kw[:4])}")
    age = features.get("domain_age_days", -1)
    if 0 <= age < 30:
        bad.append(f"Domain is very new — registered only {age} days ago")
    if features.get("has_redirect"):
        bad.append("URL redirects to a different domain")
    if features.get("subdomain_depth", 0) > 2:
        bad.append(f"Deep subdomain structure — often used to mimic legitimate domains")

    # Safe indicators
    if features.get("has_https"):
        safe.append("HTTPS present")
    if not features.get("suspicious_tld") and not features.get("is_shortened"):
        safe.append("Standard domain and TLD")
    if age > 365:
        safe.append(f"Established domain — {age} days old")

    return bad, safe


def _build_url_explanation(features: Dict, flags: List[str]) -> str:
    if not flags:
        return f"The URL {features.get('domain')} shows no significant phishing indicators."
    lines = [f"The URL was flagged as potentially malicious because:"]
    for i, f in enumerate(flags, 1):
        lines.append(f"  {i}. {f}")
    return "\n".join(lines)


def _url_recommendation(score: float) -> str:
    if score >= 65:
        return (
            "Do NOT visit this URL. Do not enter any personal or financial details. "
            "If you received this link in a message, it is likely a phishing attempt. "
            "Report at cybercrime.gov.in."
        )
    elif score >= 40:
        return "Proceed with caution. Verify this URL through official channels before entering any information."
    return "This URL appears safe, but always verify before sharing sensitive information online."


# ─── Module 3: Email Analysis ────────────────────────────────────────────────

def analyze_email(
    sender: str,
    body: str,
    subject: Optional[str],
    db: Session,
    user_id: Optional[int] = None,
) -> AnalysisResult:
    # Combine subject + body for analysis
    full_text = f"{subject or ''} {body}"
    features = extract_text_features(full_text)

    # Additional email-specific signals
    sender_flags = _check_sender(sender)
    features["sender_flags"] = sender_flags
    features["spoofed_sender"] = int(len(sender_flags) > 0)

    vec = text_vector(features)
    score = model_manager.predict_email(vec)

    # Boost score for spoofed sender
    if features["spoofed_sender"]:
        score = min(score + 20, 99)

    label = score_to_label(score)
    bad_flags, safe_flags, explanation, recommendation = build_flags_and_explanation(features, score)

    scan_id = _persist_scan(
        db, user_id, InputType.email,
        f"From: {sender}\nSubject: {subject}\n\n{body}",
        score, label, bad_flags, explanation, features
    )

    return AnalysisResult(
        scan_id=scan_id,
        input_type=InputType.email,
        risk_score=score,
        risk_label=label,
        risk_percent=f"{score:.0f}%",
        flags=bad_flags,
        safe_flags=safe_flags,
        explanation=explanation,
        recommendation=recommendation,
    )


def _check_sender(sender: str) -> List[str]:
    """Check sender address for spoofing indicators."""
    import re
    from Levenshtein import distance as lev_distance

    flags = []
    sender_lower = sender.lower()

    # Legitimate brand domains vs imposters
    BRANDS = {
        "sbi": "sbi.co.in",
        "hdfc": "hdfcbank.com",
        "icici": "icicibank.com",
        "axis": "axisbank.com",
        "kotak": "kotak.com",
        "amazon": "amazon.in",
        "flipkart": "flipkart.com",
        "paytm": "paytm.com",
        "irctc": "irctc.co.in",
        "incometax": "incometax.gov.in",
    }

    domain_match = re.search(r"@([\w.-]+)", sender_lower)
    if domain_match:
        sender_domain = domain_match.group(1)
        for brand, official in BRANDS.items():
            if brand in sender_domain and sender_domain != official and not sender_domain.endswith(f".{official}"):
                flags.append(f"Sender domain '{sender_domain}' impersonates '{official}'")
                break

        # Catch lookalike domains using Levenshtein distance
        for _, official in BRANDS.items():
            if lev_distance(sender_domain, official) in [1, 2]:
                if sender_domain != official:
                    flags.append(f"Sender domain '{sender_domain}' closely resembles '{official}' (possible lookalike)")
                    break

    return flags


# ─── Module 4: Screenshot (OCR + analysis) ────────────────────────────────────

def analyze_screenshot(ocr_text: str, db: Session, user_id: Optional[int] = None) -> AnalysisResult:
    """Receives OCR-extracted text, runs through message analysis pipeline."""
    return analyze_message(ocr_text, db, user_id, input_type=InputType.screenshot)


# ─── Module 5: QR Code ────────────────────────────────────────────────────────

def analyze_qr_decoded(decoded_value: str, db: Session, user_id: Optional[int] = None) -> AnalysisResult:
    """Receives decoded QR string. Routes to URL or UPI analysis."""
    decoded_lower = decoded_value.lower()

    if decoded_lower.startswith("upi://"):
        return analyze_upi(decoded_value, None, None, None, db, user_id, input_type=InputType.qr)
    if decoded_lower.startswith(("http://", "https://")):
        return analyze_url(decoded_value, db, user_id, input_type=InputType.qr)
    return analyze_message(decoded_value, db, user_id, input_type=InputType.qr)


# ─── Module 6: UPI Analysis ────────────────────────────────────────────────

def analyze_upi(
    upi_id: Optional[str],
    request_text: Optional[str],
    amount: Optional[float],
    request_type: Optional[str],
    db: Session,
    user_id: Optional[int] = None,
    *,
    input_type: InputType = InputType.upi,
) -> AnalysisResult:
    bad_flags = []
    safe_flags = []
    score = 10.0

    # Parse UPI string if passed
    decoded_value = upi_id if input_type == InputType.qr else None
    if upi_id and upi_id.lower().startswith("upi://"):
        try:
            parsed = urlsplit(upi_id)
        except ValueError as exc:
            raise InvalidUPI("Enter a valid UPI payment link") from exc
        action = parsed.netloc.lower()
        if action not in {"pay", "collect"}:
            raise InvalidUPI("Enter a UPI pay or collect link")
        request_type = action
        params = dict(parse_qsl(parsed.query))
        upi_id = params.get("pa", "").strip()
        if not upi_id:
            raise InvalidUPI("The UPI link is missing a payee ID")
        if amount is None and "am" in params:
            try:
                amount = float(params["am"])
            except ValueError as exc:
                raise InvalidUPI("The UPI link has an invalid amount") from exc
            if not isfinite(amount) or amount < 0:
                raise InvalidUPI("The UPI link has an invalid amount")

    # Collect request = money goes OUT from user
    is_collect = (request_type or "").lower() == "collect" or (
        request_type is None and "collect" in (request_text or "").lower()
    )
    if is_collect:
        bad_flags.append("This is a COLLECT request — approving it will SEND money FROM your account")
        score += 40

    # Check UPI ID patterns
    if upi_id:
        parts = upi_id.split("@")
        if len(parts) == 2:
            handle = parts[1].lower()
            # Non-verified merchant handle
            if not any(h in handle for h in ["paytm", "okicici", "oksbi", "okaxis", "okhdfcbank"]):
                score += 10

        if any(kw in upi_id.lower() for kw in ["refund", "reward", "prize", "cashback", "gift"]):
            bad_flags.append(f"UPI ID contains suspicious keyword: '{upi_id}'")
            score += 20

    # Analyze request text
    if request_text:
        text_feats = extract_text_features(request_text)
        if text_feats.get("prize_score", 0) > 0:
            bad_flags.append("Payment framed as prize/lottery/reward — common UPI scam tactic")
            score += 25
        if text_feats.get("urgency_score", 0) > 0:
            bad_flags.append("Urgent payment language detected")
            score += 15

    # High amount warning
    if amount and amount > 1000:
        bad_flags.append(f"Large payment amount: ₹{amount:,.0f}")
        score += 10

    if not bad_flags:
        safe_flags.append("No suspicious indicators in UPI request")

    score = min(score, 99.0)
    label = score_to_label(score)

    # UPI-specific explanation
    explanation_parts = []
    if is_collect:
        explanation_parts.append(
            "⚠️  This is a COLLECT request, not a payment to you.\n"
            "When you approve a collect request, money leaves YOUR account.\n"
            "Scammers send collect requests disguised as refunds, prizes, or cashback."
        )
    for f in bad_flags:
        explanation_parts.append(f"• {f}")
    explanation = "\n".join(explanation_parts) if explanation_parts else "No UPI fraud indicators detected."

    recommendation = (
        "DECLINE this UPI request. Legitimate refunds are credited automatically — "
        "no institution ever sends a collect request to give you money."
        if score >= 40 else
        "This request appears low risk. Always verify the payee's identity before approving."
    )

    raw = f"UPI: {upi_id or 'N/A'} | Amount: ₹{amount or 0} | Type: {request_type or 'unknown'} | {request_text or ''}"
    scan_id = _persist_scan(
        db, user_id, input_type, decoded_value or raw, score, label,
        bad_flags, explanation, {}, decoded_value=decoded_value
    )

    return AnalysisResult(
        scan_id=scan_id,
        input_type=input_type,
        risk_score=score,
        risk_label=label,
        risk_percent=f"{score:.0f}%",
        flags=bad_flags,
        safe_flags=safe_flags,
        explanation=explanation,
        recommendation=recommendation,
        decoded_value=decoded_value,
        features={"is_collect_request": is_collect, "amount": amount, "upi_id": upi_id},
    )
