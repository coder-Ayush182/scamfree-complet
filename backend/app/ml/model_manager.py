"""
Model Manager
Loads all trained ML models at startup and provides inference methods.
Falls back to rule-based scoring if models haven't been trained yet.
"""
import os
import joblib
import numpy as np
from typing import Optional, Dict, Any
from pathlib import Path

from app.core.config import settings


class ModelManager:
    def __init__(self):
        self.message_model = None
        self.url_model = None
        self.email_model = None
        self._model_dir = Path(settings.MODEL_DIR)

    def load_all(self):
        self._model_dir.mkdir(parents=True, exist_ok=True)
        self.message_model = self._load("message_classifier.pkl")
        self.url_model = self._load("url_classifier.pkl")
        self.email_model = self._load("email_classifier.pkl")

        loaded = sum(1 for m in [self.message_model, self.url_model, self.email_model] if m)
        print(f"  Models loaded: {loaded}/3 (missing models use rule-based fallback)")

    def _load(self, filename: str):
        path = self._model_dir / filename
        if path.exists():
            try:
                return joblib.load(path)
            except Exception as e:
                print(f"  Warning: could not load {filename}: {e}")
        return None

    # ── Inference methods ─────────────────────────────────────────────────

    def predict_message(self, feature_vector: list) -> float:
        """Returns risk score 0-100."""
        if self.message_model:
            proba = self.message_model.predict_proba([feature_vector])[0]
            return round(float(proba[1]) * 100, 1)
        return self._rule_based_score_from_vector(feature_vector, "message")

    def predict_url(self, feature_vector: list) -> float:
        if self.url_model:
            proba = self.url_model.predict_proba([feature_vector])[0]
            return round(float(proba[1]) * 100, 1)
        return self._rule_based_score_from_vector(feature_vector, "url")

    def predict_email(self, feature_vector: list) -> float:
        if self.email_model:
            proba = self.email_model.predict_proba([feature_vector])[0]
            return round(float(proba[1]) * 100, 1)
        # Reuse message model for email body
        if self.message_model:
            proba = self.message_model.predict_proba([feature_vector])[0]
            return round(float(proba[1]) * 100, 1)
        return self._rule_based_score_from_vector(feature_vector, "message")

    # ── Rule-based fallback ───────────────────────────────────────────────

    def _rule_based_score_from_vector(self, vec: list, mode: str) -> float:
        """
        Heuristic scoring used when no trained model is available.
        Keeps the platform functional out of the box.
        """
        if mode == "url":
            # vec order: url_length, has_https, num_dots, num_hyphens,
            # num_underscores, num_at, digit_ratio, num_special,
            # suspicious_tld, is_shortened, is_ip_url, num_phishing_kw,
            # subdomain_depth, path_length, query_length, domain_age, has_redirect
            score = 10.0
            score += 0 if vec[1] else 20        # no HTTPS
            score += min(vec[11] * 12, 36)       # phishing keywords
            score += vec[8] * 20                 # suspicious TLD
            score += vec[9] * 15                 # URL shortener
            score += vec[10] * 25               # IP-based URL
            score += min(vec[0] / 10, 10)       # long URL
            score += vec[16] * 10               # redirect
        else:
            # vec order: text_length, word_count, exclamation, caps_ratio,
            # has_url, url_count, has_shortened_url, has_phone, has_amount,
            # urgency, prize, payment, impersonation, threat, personal_info
            score = 5.0
            score += vec[9] * 100 * 0.30        # urgency
            score += vec[10] * 100 * 0.25       # prize
            score += vec[11] * 100 * 0.20       # payment
            score += vec[12] * 100 * 0.15       # impersonation
            score += vec[13] * 100 * 0.10       # threat
            score += vec[14] * 100 * 0.10       # personal info
            score += vec[6] * 15                # shortened URL
            score += vec[2] * 3                 # exclamations
            if vec[4] and vec[9] and vec[14]:
                score = max(score, 40)          # Link, urgency, and sensitive-data language together.

        return round(min(max(score, 2.0), 99.0), 1)


model_manager = ModelManager()
