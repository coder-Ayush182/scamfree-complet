"""
URL Feature Extractor
Extracts ~20 features from a URL for phishing detection.
"""
import re
from ipaddress import ip_address
import tldextract
from urllib.parse import urlsplit
from typing import Dict, Any

# Common URL shorteners
URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly",
    "short.link", "is.gd", "cli.gs", "yfrog.com", "migre.me",
    "ff.im", "tiny.cc", "url4.eu", "tr.im", "twit.ac",
    "su.pr", "twurl.nl", "snipurl.com", "short.to", "budurl.com",
    "ping.fm", "post.ly", "just.as", "bkite.com", "snipr.com",
    "fic.kr", "loopt.us", "doiop.com", "posted.at"
}

# Suspicious TLDs common in phishing
SUSPICIOUS_TLDS = {
    "xyz", "top", "click", "win", "site", "online", "tech",
    "club", "info", "loan", "work", "party", "gq", "ml",
    "cf", "ga", "tk", "pw", "cc", "su"
}

# Keywords that often appear in phishing URLs
PHISHING_KEYWORDS = [
    "login", "signin", "verify", "secure", "account", "update",
    "confirm", "banking", "bank", "password", "credential",
    "paypal", "paytm", "hdfc", "sbi", "icici", "amazon",
    "flipkart", "ebay", "apple", "microsoft", "google",
    "prize", "winner", "claim", "free", "lucky", "reward",
    "kyc", "aadhar", "pan", "otp", "refund", "cashback"
]

SUSPICIOUS_CHARS_PATTERN = re.compile(r"[@!#$%^&*]")
extract_domain = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)


class InvalidURL(ValueError):
    pass


def extract_url_features(url: str) -> Dict[str, Any]:
    """Return a dict of features used by the ML model and for display."""
    features: Dict[str, Any] = {}

    url = url.strip()
    if not url or any(char.isspace() or ord(char) < 32 for char in url):
        raise InvalidURL("Enter a valid HTTP or HTTPS URL")
    has_scheme = bool(re.match(r"^[a-z][a-z0-9+.-]*://", url, flags=re.IGNORECASE))
    if not has_scheme:
        url = "http:" + url if url.startswith("//") else "http://" + url
    try:
        parsed = urlsplit(url)
        host = parsed.hostname
        parsed.port  # Validate explicit ports.
        if parsed.scheme not in {"http", "https"} or not host or (not has_scheme and parsed.username is not None):
            raise ValueError
        is_ip = _is_ip_address(host)
        if not is_ip:
            labels = host.rstrip(".").encode("idna").decode("ascii").split(".")
            if not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels):
                raise ValueError
    except ValueError as exc:
        raise InvalidURL("Enter a valid HTTP or HTTPS URL") from exc
    ext = extract_domain(host)
    registered_domain = f"{ext.domain}.{ext.suffix}" if ext.domain and ext.suffix else ""

    # Basic structural features
    features["url_length"] = len(url)
    features["domain"] = registered_domain or host
    features["tld"] = ext.suffix or ""
    features["subdomain"] = ext.subdomain or ""
    features["path_length"] = len(parsed.path)
    features["query_length"] = len(parsed.query)
    features["has_https"] = int(parsed.scheme == "https")
    features["num_dots"] = url.count(".")
    features["num_hyphens"] = url.count("-")
    features["num_underscores"] = url.count("_")
    features["num_slashes"] = url.count("/")
    features["num_at_signs"] = url.count("@")
    features["num_digits"] = sum(c.isdigit() for c in url)
    features["digit_ratio"] = round(features["num_digits"] / max(len(url), 1), 4)
    features["num_special_chars"] = len(SUSPICIOUS_CHARS_PATTERN.findall(url))

    # Suspicious TLD
    features["suspicious_tld"] = int(features["tld"].lower() in SUSPICIOUS_TLDS)

    # URL shortener
    features["is_shortened"] = int(
        registered_domain in URL_SHORTENERS
        or ext.domain in {"bit", "tinyurl", "goo", "ow"}
    )

    # IP-based URL
    features["is_ip_url"] = int(is_ip)

    # Phishing keywords in URL
    url_lower = url.lower()
    matched_keywords = [kw for kw in PHISHING_KEYWORDS if kw in url_lower]
    features["num_phishing_keywords"] = len(matched_keywords)
    features["matched_keywords"] = matched_keywords

    # Subdomain depth
    features["subdomain_depth"] = len(ext.subdomain.split(".")) if ext.subdomain else 0

    # Preserve model input columns using the defaults for unobserved network signals.
    features["domain_age_days"] = -1
    features["has_redirect"] = 0

    return features


def _is_ip_address(host: str) -> bool:
    try:
        ip_address(host)
        return True
    except ValueError:
        return False


def features_to_model_vector(features: Dict[str, Any]) -> list:
    """Convert features dict to ordered list for ML model input."""
    return [
        features.get("url_length", 0),
        features.get("has_https", 0),
        features.get("num_dots", 0),
        features.get("num_hyphens", 0),
        features.get("num_underscores", 0),
        features.get("num_at_signs", 0),
        features.get("digit_ratio", 0),
        features.get("num_special_chars", 0),
        features.get("suspicious_tld", 0),
        features.get("is_shortened", 0),
        features.get("is_ip_url", 0),
        features.get("num_phishing_keywords", 0),
        features.get("subdomain_depth", 0),
        features.get("path_length", 0),
        features.get("query_length", 0),
        min(features.get("domain_age_days", -1), 3650),  # cap at 10 years
        features.get("has_redirect", 0),
    ]
