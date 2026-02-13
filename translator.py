"""
translator.py

Handles Spanish → English translation for article titles.

By default it uses googletrans (free).
Optionally supports Google Cloud Translate API if an API key is provided.
"""

import os
import time
import logging
import requests
from typing import Optional

log = logging.getLogger(__name__)

# Configuration from environment
PROVIDER = os.getenv("TRANSLATION_PROVIDER", "googletrans").lower()
GOOGLE_API_KEY = os.getenv("GOOGLE_TRANSLATE_API_KEY", "").strip()

REQUEST_TIMEOUT = 10
RETRY_ATTEMPTS = 3
RETRY_DELAY = 2

# Create googletrans translator once (avoids recreating per request)
_GOOGLETRANS_TRANSLATOR = None

if PROVIDER == "googletrans":
    try:
        from googletrans import Translator
        _GOOGLETRANS_TRANSLATOR = Translator()
    except ImportError:
        _GOOGLETRANS_TRANSLATOR = None


def translate_title(text: str, source: str = "es", target: str = "en") -> str:
    """
    Translates a single title.
    If translation fails, returns the original title with a prefix.
    """
    if not text or not text.strip():
        return text

    result: Optional[str] = None

    if PROVIDER == "google_cloud":
        result = _translate_google_cloud(text, source, target)
    else:
        result = _translate_googletrans(text, source, target)

        # Fallback to cloud if available
        if result is None and GOOGLE_API_KEY:
            log.info("googletrans failed, trying Google Cloud API")
            result = _translate_google_cloud(text, source, target)

    if result:
        log.info(f"Translated: {text[:40]} → {result[:40]}")
        return result

    log.warning(f"Translation failed for: {text[:60]}")
    return f"[Translation unavailable] {text}"


def translate_titles(
    titles: list[str],
    source: str = "es",
    target: str = "en"
) -> list[str]:
    """
    Translates a list of titles and returns them in order.
    """
    if not titles:
        return []

    log.info(
        f"Translating {len(titles)} title(s) using "
        f"{'Google Cloud' if PROVIDER == 'google_cloud' else 'googletrans'}"
    )

    translated = []

    for i, title in enumerate(titles, start=1):
        log.info(f"[{i}/{len(titles)}] Translating")
        result = translate_title(title, source, target)
        translated.append(result)

        # Small delay to avoid hitting rate limits
        if i < len(titles):
            time.sleep(0.3)

    return translated


# -------- googletrans backend --------

def _translate_googletrans(
    text: str,
    source: str,
    target: str
) -> Optional[str]:

    if not _GOOGLETRANS_TRANSLATOR:
        log.error("googletrans not installed. Run: pip install googletrans==4.0.0rc1")
        return None

    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            result = _GOOGLETRANS_TRANSLATOR.translate(
                text,
                src=source,
                dest=target
            )

            if result and result.text:
                return result.text.strip()

        except Exception as exc:
            log.warning(f"googletrans error (attempt {attempt}): {exc}")

        if attempt < RETRY_ATTEMPTS:
            time.sleep(RETRY_DELAY * attempt)

    return None


# -------- Google Cloud backend --------

def _translate_google_cloud(
    text: str,
    source: str,
    target: str
) -> Optional[str]:

    if not GOOGLE_API_KEY:
        log.error("GOOGLE_TRANSLATE_API_KEY not set.")
        return None

    endpoint = "https://translation.googleapis.com/language/translate/v2"

    payload = {
        "q": text,
        "source": source,
        "target": target,
        "format": "text",
        "key": GOOGLE_API_KEY,
    }

    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            resp = requests.post(endpoint, json=payload, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()

            data = resp.json()
            translations = data.get("data", {}).get("translations", [])

            if translations:
                return translations[0]["translatedText"].strip()

        except requests.HTTPError:
            log.error("Google Cloud API returned an error response")
            if resp.status_code in (400, 403):
                return None

        except requests.Timeout:
            log.warning("Google Cloud request timed out")

        except requests.ConnectionError as exc:
            log.warning(f"Connection error: {exc}")

        if attempt < RETRY_ATTEMPTS:
            time.sleep(RETRY_DELAY * attempt)

    return None
