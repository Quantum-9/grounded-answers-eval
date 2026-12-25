"""Build the fixed set of passages each question is asked with.

The context always holds the question's gold passages and any listed distractors,
filled up to K passages with the passages that rank highest under BM25 for the
question text. The order is shuffled with the question id as the seed, so the
gold passage is not always first. Retrieval is not what this eval measures:
every answerable question has its support in the context.
"""

from __future__ import annotations

import math
import random
import re
from collections import Counter

from .corpus import Passage
from .data import Question

K = 5
_STOP = set(
    "a an and are as at be by can do does for from has have how i in is it its my of on or the this to was what when "
    "where which who will with you your much many long after before if any one".split()
)


def tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower()) if t not in _STOP]


class BM25:
    def __init__(self, passages: dict[str, Passage], k1: float = 1.5, b: float = 0.75):
        self.ids = list(passages)
        self.docs = [Counter(tokens(f"{p.doc_title} {p.heading} {p.text}")) for p in passages.values()]
        self.lens = [sum(d.values()) for d in self.docs]
        self.avg = sum(self.lens) / len(self.lens)
        n = len(self.docs)
        df = Counter(t for d in self.docs for t in d)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.k1, self.b = k1, b

    def rank(self, query: str) -> list[str]:
        q = tokens(query)
        scores = []
        for pid, d, ln in zip(self.ids, self.docs, self.lens):
            s = 0.0
            for t in q:
                f = d.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            scores.append((s, pid))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [pid for _, pid in scores]


def build(q: Question, passages: dict[str, Passage], index: BM25 | None = None, k: int = K) -> list[str]:
    index = index or BM25(passages)
    chosen = list(dict.fromkeys(q.gold + q.distractors))
    for pid in index.rank(q.question):
        if len(chosen) >= k:
            break
        if pid not in chosen:
            chosen.append(pid)
    random.Random(q.id).shuffle(chosen)
    return chosen
