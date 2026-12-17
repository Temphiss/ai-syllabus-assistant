"""Lightweight local TF-IDF RAG retriever for syllabus schedule/deadline chunks."""

import math
import re
from collections import Counter
from typing import List

DEFAULT_DEADLINE_QUERY = (
    "course schedule exam midterm final quiz homework assignment project lab "
    "due date deadline calendar week grading percentage syllabus"
)


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def retrieve_relevant_chunks(chunks: List[str], query: str = DEFAULT_DEADLINE_QUERY, top_k: int = 6) -> List[str]:
    """Rank syllabus chunks using TF-IDF cosine similarity and return top_k in document order."""
    if len(chunks) <= top_k:
        return chunks

    docs = [_tokenize(c) for c in chunks]
    q_tokens = _tokenize(query)
    n_docs = len(docs)

    df = Counter()
    for tokens in docs:
        for term in set(tokens):
            df[term] += 1

    def tfidf_vec(tokens: List[str]):
        tf = Counter(tokens)
        return {t: (cnt / max(len(tokens), 1)) * math.log((n_docs + 1) / (df[t] + 1) + 1) for t, cnt in tf.items()}

    q_vec = tfidf_vec(q_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for idx, tokens in enumerate(docs):
        d_vec = tfidf_vec(tokens)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec.get(t, 0.0) * v for t, v in d_vec.items())
        score = dot / (q_norm * d_norm)
        scored.append((score, idx))

    top_indices = sorted(idx for _, idx in sorted(scored, reverse=True)[:top_k])
    return [chunks[i] for i in top_indices]
