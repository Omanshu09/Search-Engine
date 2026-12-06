import re
from typing import List

_STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "is", "are", "was",
    "were", "be", "been", "being", "to", "of", "in", "on", "for", "with",
    "at", "by", "from", "as", "that", "this", "it", "its", "into", "than",
    "so", "such", "not", "no", "do", "does", "did", "can", "could", "will",
    "would", "should", "may", "might", "about", "over", "under",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


class Tokenizer:
    def __init__(self, remove_stopwords: bool = True):
        self.remove_stopwords = remove_stopwords

    def tokenize(self, text: str) -> List[str]:
        tokens = _TOKEN_RE.findall(text.lower())
        if self.remove_stopwords:
            tokens = [t for t in tokens if t not in _STOPWORDS]
        return tokens
