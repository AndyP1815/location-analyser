"""Pull candidate place names out of free text.

Uses spaCy NER when a model is installed (best quality). Otherwise falls back to a
crude capitalised-phrase heuristic so the API still works out of the box.
"""
import logging
import os
import re
from functools import lru_cache

logger = logging.getLogger(__name__)

PLACE_LABELS = {"GPE", "LOC", "FAC"}  # countries/cities, natural locations, buildings/landmarks

_CAPITALISED_PHRASE = re.compile(r"\b[A-Z][\w'’-]*(?:\s+(?:(?:of|de|der|van|la|le)\s+)?[A-Z][\w'’-]*)*")
_SENTENCE_START = re.compile(r"(?:^|[.!?]\s+)$")
_STOPWORDS = {
    "I", "The", "A", "An", "And", "But", "Or", "If", "In", "On", "At", "To", "We", "He", "She",
    "They", "It", "This", "That", "My", "Our", "Your", "Their", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday", "Sunday", "January", "February", "March", "April", "May",
    "June", "July", "August", "September", "October", "November", "December",
}


@lru_cache(maxsize=1)
def _load_nlp():
    try:
        import spacy

        model = os.getenv("SPACY_MODEL", "en_core_web_sm")
        return spacy.load(model)
    except Exception as exc:  # spaCy or the model isn't installed
        logger.warning("spaCy unavailable (%s); using regex fallback for place extraction.", exc)
        return None


def _regex_candidates(text: str) -> list[str]:
    found = []
    for m in _CAPITALISED_PHRASE.finditer(text):
        phrase = re.sub(r"^The\s+", "", m.group().strip())
        single_word = " " not in phrase
        at_sentence_start = bool(_SENTENCE_START.search(text[: m.start()]))
        if phrase in _STOPWORDS:
            continue
        if single_word and at_sentence_start:
            continue  # "Yesterday we..." is probably not a place
        found.append(phrase)
    return found


def extract_place_names(text: str) -> list[str]:
    """Return unique candidate place names, in order of first appearance."""
    nlp = _load_nlp()
    if nlp is not None:
        names = [ent.text.strip() for ent in nlp(text).ents if ent.label_ in PLACE_LABELS]
    else:
        names = _regex_candidates(text)

    seen: set[str] = set()
    unique = []
    for name in names:
        key = name.casefold()
        if name and key not in seen:
            seen.add(key)
            unique.append(name)
    return unique
