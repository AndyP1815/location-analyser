
"""Extract geographical place names from Dutch and English text."""

import logging
import spacy
from functools import lru_cache

logger = logging.getLogger(__name__)

PLACE_LABELS = {"GPE"}

@lru_cache(maxsize=2)
def _load_nlp(language: str):
    models = {
        "nl": "nl_core_news_lg",
        "en": "en_core_web_sm",
    }

    try:
        return spacy.load(models[language])
    except Exception as exc:
        logger.warning("Could not load %s model: %s", language, exc)
        return None


def _detect_language(text: str) -> str:
    """Basic language detection using langdetect."""
    from langdetect import detect

    try:
        language = detect(text)
        return "nl" if language == "nl" else "en"
    except Exception:
        return "en"


def extract_place_names(text: str) -> list[str]:
    """Return unique geographical names in order of appearance."""

    language = _detect_language(text)
    nlp = _load_nlp(language)

    if nlp is None:
        logger.warning("No NLP model available for language: %s", language)
        return []

    doc = nlp(text)

    names = [
        ent.text.strip()
        for ent in doc.ents
        if ent.label_ in PLACE_LABELS
    ]

    return list(dict.fromkeys(name for name in names if name))
