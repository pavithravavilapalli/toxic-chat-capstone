"""
text_clean.py — shared text preprocessing for the toxicity classifier.

Deliberately does NOT depend on NLTK so the ML environment has no first-run
network dependency (NLTK's stopwords/wordnet corpora require `nltk.download`,
which needs internet access). Instead it uses a compact built-in stopword list
and a lightweight suffix-stripping stemmer, which is enough for a TF-IDF +
linear classifier pipeline.
"""
import re

STOPWORDS = {
    "a","an","the","and","or","but","if","of","at","by","for","with","about",
    "against","between","into","through","during","before","after","above",
    "below","to","from","up","down","in","out","on","off","over","under",
    "again","further","then","once","here","there","when","where","why","how",
    "all","any","both","each","few","more","most","other","some","such","no",
    "nor","not","only","own","same","so","than","too","very","s","t","can",
    "will","just","don","should","now","i","me","my","myself","we","our",
    "ours","ourselves","you","your","yours","yourself","yourselves","he","him",
    "his","himself","she","her","hers","herself","it","its","itself","they",
    "them","their","theirs","themselves","what","which","who","whom","this",
    "that","these","those","am","is","are","was","were","be","been","being",
    "have","has","had","having","do","does","did","doing","would","could",
}

URL_RE = re.compile(r"http\S+|www\.\S+")
NON_ALPHA_RE = re.compile(r"[^a-z\s]")
WHITESPACE_RE = re.compile(r"\s+")


def _simple_stem(word: str) -> str:
    """Very small suffix stripper — not linguistically perfect, but consistent
    and dependency-free. Good enough for TF-IDF term matching."""
    for suffix in ("ing", "edly", "edly", "ed", "ies", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def clean_text(text: str) -> str:
    """lowercase -> strip URLs/punctuation -> tokenize -> drop stopwords -> stem"""
    if not isinstance(text, str):
        return ""
    text = text.lower()
    text = URL_RE.sub(" ", text)
    text = NON_ALPHA_RE.sub(" ", text)
    text = WHITESPACE_RE.sub(" ", text).strip()

    tokens = [t for t in text.split(" ") if t and t not in STOPWORDS]
    tokens = [_simple_stem(t) for t in tokens]
    return " ".join(tokens)
