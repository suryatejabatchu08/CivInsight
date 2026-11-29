import logging
import re
from collections.abc import Callable
from uuid import uuid4

import requests
from bs4 import BeautifulSoup
from deep_translator.constants import BASE_URLS

from ..schemas import LanguageCode

logger = logging.getLogger(__name__)

PROTECTED = (
    r"https?://[^\s<>\])]+|\[\d+\]|"
    r"(?<!\w)(?i:ZXQCIV[A-Z0-9]+QXZ)(?!\w)|"
    r"(?<!\w)(?:[A-Z][a-z]+\s+){1,7}(?:Yojana|Nidhi|Karyakram)(?!\w)|"
    r"(?<!\w)[A-Z]{2,}(?:[-‐‑–][A-Z0-9]+)*(?!\w)|"
    r"\b\d{1,2} (?:January|February|March|April|May|June|July|August|September|October|November|December) \d{4}\b|"
    r"(?<!\w)(?:[₹$€]\s*)?\d+(?:[,.:/-]\d+)*(?:\s?%)?"
)

SUPPORTED_LANGUAGES: dict[LanguageCode, str] = {
    "en": "English",
    "hi": "Hindi",
    "te": "Telugu",
    "ta": "Tamil",
    "ml": "Malayalam",
    "kn": "Kannada",
    "bn": "Bengali",
    "mr": "Marathi",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "ur": "Urdu",
    "or": "Odia",
    "as": "Assamese",
}


class TranslationUnavailable(RuntimeError):
    pass


class TranslationService:
    @staticmethod
    def translate_text(
        text: str, source_lang: str, target_lang: str, *, protected: tuple[str, ...] = (),
        fallback: Callable[[str, str, str], str] | None = None,
    ) -> str:
        """Use the legacy Google mobile translation flow with a finite timeout."""
        if not text.strip() or source_lang == target_lang:
            return text
        names = [
            r"\s+".join(re.escape(part) for part in name.split())
            for name in sorted(set(protected), key=len, reverse=True) if name.strip()
        ]
        pattern = re.compile("|".join([*(rf"(?<!\w)(?i:{name})(?!\w)" for name in names), PROTECTED]))
        terms = []
        prefix = f"ZXQCIV{uuid4().hex[:6].upper()}X"
        while prefix in text.upper():
            prefix = f"ZXQCIV{uuid4().hex[:6].upper()}X"

        def mask(match: re.Match) -> str:
            terms.append(match[0])
            return f"{prefix}{len(terms)}QXZ"

        masked = pattern.sub(mask, text)

        def restore(translated: str) -> str:
            if not translated.strip():
                raise TranslationUnavailable("Translation returned no usable text.")
            for index, term in enumerate(terms, start=1):
                marker = re.compile(f"{prefix}{index}QXZ", re.IGNORECASE)
                translated, count = marker.subn(lambda _: term, translated)
                if count != 1:
                    raise TranslationUnavailable("Translation could not preserve answer references.")
            return translated.strip()

        try:
            response = requests.get(
                BASE_URLS["GOOGLE_TRANSLATE"],
                params={"sl": source_lang, "tl": target_lang, "q": masked},
                timeout=(4, 8),
            )
            response.raise_for_status()
            element = BeautifulSoup(response.text, "html.parser").select_one(".t0, .result-container")
            return restore(element.get_text() if element else "")
        except (requests.RequestException, TranslationUnavailable) as exc:
            logger.warning("Translation %s to %s failed (%s)", source_lang, target_lang, type(exc).__name__)
            if fallback is None:
                raise TranslationUnavailable("Translation is temporarily unavailable. Try again or choose English.") from exc
        return restore(fallback(masked, source_lang, target_lang))
