import logging

from deep_translator import GoogleTranslator

from ..schemas import LanguageCode

logger = logging.getLogger(__name__)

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


class TranslationService:
    @staticmethod
    def translate_text(text: str, source_lang: str, target_lang: str) -> str:
        """Reuse Google Translate with the original text as a fallback."""
        if not text.strip() or source_lang == target_lang:
            return text
        try:
            return GoogleTranslator(source=source_lang, target=target_lang).translate(text) or text
        except Exception:
            logger.warning("Translation from %s to %s failed", source_lang, target_lang)
            return text
