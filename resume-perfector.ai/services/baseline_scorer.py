import math
import re
from collections import Counter

_STOPWORDS = frozenset(
    {
        "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
        "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
        "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
        "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
        "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
        "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more",
        "most", "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once",
        "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same",
        "she", "should", "so", "some", "such", "than", "that", "the", "their", "theirs",
        "them", "themselves", "then", "there", "these", "they", "this", "those", "through",
        "to", "too", "under", "until", "up", "very", "was", "we", "were", "what", "when",
        "where", "which", "while", "who", "whom", "why", "will", "with", "you", "your",
        "yours", "yourself", "yourselves",
        # Common JD filler words
        "role", "team", "work", "working", "experience", "years", "year", "strong",
        "ability", "skills", "skill", "looking", "seeking", "including", "using",
        "build", "building", "design", "develop", "developing", "good", "great",
        "excellent", "preferred", "required", "responsibilities", "requirements",
        "candidate", "join", "company", "position", "must", "plus", "etc",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[+#./-][a-z0-9]+)*[+#]*")


def tokenize(text):
    if not text:
        return []
    tokens = []
    for match in _TOKEN_RE.findall(text.lower()):
        cleaned = match.strip(".-/")
        if len(cleaned) < 2 and cleaned not in {"c", "r"}:
            continue
        if cleaned in _STOPWORDS:
            continue
        tokens.append(cleaned)
    return tokens


def _cosine_similarity(counter_a, counter_b):
    if not counter_a or not counter_b:
        return 0.0
    shared = set(counter_a.keys()) & set(counter_b.keys())
    dot = sum(counter_a[k] * counter_b[k] for k in shared)
    norm_a = math.sqrt(sum(v * v for v in counter_a.values()))
    norm_b = math.sqrt(sum(v * v for v in counter_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def compute_deterministic_match(jd_text, resume_text, top_k_keywords=25):
    """Compute a deterministic lexical/TF-cosine baseline match score (0-100)."""
    jd_tokens = tokenize(jd_text)
    resume_tokens = tokenize(resume_text)

    if not jd_tokens or not resume_tokens:
        return {
            "overall_score": 0,
            "keyword_coverage_pct": 0,
            "cosine_similarity_pct": 0,
            "matched_keywords": [],
            "missing_keywords": [],
        }

    jd_counts = Counter(jd_tokens)
    resume_counts = Counter(resume_tokens)
    resume_vocab = set(resume_counts.keys())

    # Top-K weighted JD keywords (preferring repeated terms & preserving order on ties)
    top_jd_keywords = [
        kw for kw, _ in jd_counts.most_common(top_k_keywords)
    ]

    matched = [kw for kw in top_jd_keywords if kw in resume_vocab]
    missing = [kw for kw in top_jd_keywords if kw not in resume_vocab]

    keyword_coverage = len(matched) / len(top_jd_keywords) if top_jd_keywords else 0.0
    cosine_sim = _cosine_similarity(jd_counts, resume_counts)

    # Combine lexical coverage (65%) and TF cosine similarity (35%)
    combined = (0.65 * keyword_coverage) + (0.35 * cosine_sim)
    overall_score = max(0, min(100, int(round(combined * 100))))

    return {
        "overall_score": overall_score,
        "keyword_coverage_pct": int(round(keyword_coverage * 100)),
        "cosine_similarity_pct": int(round(cosine_sim * 100)),
        "matched_keywords": matched,
        "missing_keywords": missing,
    }
