"""
text_analysis.py

Simple text processing on translated article titles.
Counts repeated words after basic normalization.
"""

import re
import logging
from collections import Counter
from typing import Iterator

log = logging.getLogger(__name__)


# Basic English stopword list (kept local to avoid external dependencies)
ENGLISH_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "the", "this", "that", "these", "those",
    "and", "but", "or", "nor", "for", "yet", "so",
    "because", "since", "while", "although", "unless",
    "at", "by", "for", "from", "in", "into", "of", "off",
    "on", "onto", "out", "over", "past", "to", "under",
    "until", "up", "with", "within", "without",
    "about", "above", "across", "after", "against",
    "before", "behind", "below", "between", "beyond",
    "during", "inside", "near", "through", "toward",
    "i", "me", "my", "you", "your",
    "he", "him", "his", "she", "her",
    "it", "its", "we", "us", "our",
    "they", "them", "their",
    "am", "is", "are", "was", "were", "be", "been",
    "have", "has", "had", "do", "does", "did",
    "will", "would", "should", "may", "might",
    "can", "could", "must",
    "not", "no", "more", "most", "just", "also",
    "than", "then", "when", "where", "why", "how",
    "all", "any", "both", "each", "few", "many",
    "other", "such", "same", "only", "very",
    "now", "here", "there", "again",
    "new", "one", "first", "last",
    "s",
})


def analyse_titles(
    titles: list[str],
    min_count: int = 2,
    top_n: int = 20,
) -> dict[str, int]:
    """
    Runs a basic frequency analysis on the given titles.
    Returns words appearing more than `min_count` times.
    """

    log.info("Starting text analysis")

    if not titles:
        log.warning("No titles provided.")
        return {}

    # Combine titles into one text block
    corpus = " ".join(titles)

    # Normalize and tokenize
    tokens = list(_normalize(corpus))

    # Count frequency
    freq = Counter(tokens)

    # Filter words appearing more than min_count
    frequent = {
        word: count
        for word, count in freq.items()
        if count > min_count
    }

    # Sort by frequency (descending), then alphabetically
    frequent = dict(sorted(frequent.items(), key=lambda x: (-x[1], x[0])))

    _print_report(titles, corpus, tokens, freq, frequent, min_count, top_n)

    return frequent


# ─────────────────────────────────────────────────────────────
# Normalization
# ─────────────────────────────────────────────────────────────

def _normalize(text: str) -> Iterator[str]:
    """
    Lowercase, remove punctuation and stopwords,
    and yield cleaned tokens.
    """
    text = text.lower()

    # Replace hyphens with space
    text = re.sub(r"[-–—]", " ", text)

    # Remove non-alphabetic characters
    text = re.sub(r"[^a-z\s]", "", text)

    for token in text.split():
        if len(token) >= 2 and token not in ENGLISH_STOPWORDS:
            yield token


# ─────────────────────────────────────────────────────────────
# Reporting
# ─────────────────────────────────────────────────────────────

def _print_report(
    titles: list[str],
    corpus: str,
    tokens: list[str],
    freq: Counter,
    frequent: dict[str, int],
    min_count: int,
    top_n: int,
) -> None:

    print("\n" + "=" * 60)
    print("TEXT ANALYSIS")
    print("=" * 60)

    print("\nInput Titles:")
    for i, title in enumerate(titles, 1):
        print(f"{i}. {title}")

    print("\nCorpus Stats:")
    print(f"Total characters : {len(corpus)}")
    print(f"Total tokens     : {len(tokens)}")
    print(f"Unique tokens    : {len(freq)}")

    print(f"\nTop {top_n} Words:")
    for word, count in freq.most_common(top_n):
        print(f"{word:<20} {count}")

    print(f"\nWords appearing more than {min_count} times:")
    if frequent:
        for word, count in list(frequent.items())[:top_n]:
            print(f"{word:<20} {count}")
    else:
        print("No words exceed the specified threshold.")

    print("=" * 60 + "\n")
