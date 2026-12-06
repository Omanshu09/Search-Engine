from typing import List

from backend.indexing.tokenizer import Tokenizer
from backend.utils.text import split_sentences, truncate

_TOKENIZER = Tokenizer(remove_stopwords=True)
_MIN_WORDS = 6
_MAX_WORDS = 60


def _usable(sentence: str) -> bool:
    words = sentence.split()
    if not _MIN_WORDS <= len(words) <= _MAX_WORDS:
        return False
    letters = sum(ch.isalpha() for ch in sentence)
    return letters / max(len(sentence), 1) > 0.6


def relevant_sentences(text: str, query: str, limit: int = 3) -> List[str]:
    terms = set(_TOKENIZER.tokenize(query))
    sentences = [s for s in split_sentences(text) if _usable(s)]
    if not sentences:
        return []

    scored = []
    for position, sentence in enumerate(sentences):
        tokens = set(_TOKENIZER.tokenize(sentence))
        overlap = len(terms & tokens)
        if terms and overlap == 0:
            continue
        coverage = overlap / len(terms) if terms else 0.0
        scored.append((coverage, -position, position, sentence))

    scored.sort(reverse=True)
    chosen = sorted(scored[:limit], key=lambda item: item[2])
    return [item[3] for item in chosen]


def best_passage(text: str, query: str, max_chars: int = 320) -> str:
    sentences = relevant_sentences(text, query, limit=2)
    if not sentences:
        return ""
    return truncate(" ".join(sentences), max_chars)


def relevant_text(text: str, query: str, max_chars: int = 3000) -> str:
    sentences = relevant_sentences(text, query, limit=14)
    if not sentences:
        return text[:max_chars]
    return truncate(" ".join(sentences), max_chars)
