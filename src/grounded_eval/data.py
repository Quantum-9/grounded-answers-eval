"""The question set: loading, validation and the fixed dev/test split."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from . import corpus

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
QUESTIONS = DATA_DIR / "questions.jsonl"

ANSWERABLE = ("single", "multi", "superseded")
NO_ANSWER = ("unanswerable", "false_premise")
CATEGORIES = ANSWERABLE + NO_ANSWER
KINDS = ("text", "yesno", "unanswerable", "false_premise")
DEV_SHARE = 0.4


@dataclass(frozen=True)
class Question:
    id: str
    split: str
    category: str
    kind: str
    question: str
    answers: list[list[str]] = field(default_factory=list)  # every group must match one of its aliases
    reject: list[str] = field(default_factory=list)  # any match makes the answer wrong
    gold: list[str] = field(default_factory=list)  # passages that together support the answer
    distractors: list[str] = field(default_factory=list)  # passages always put in the context
    topic: str = ""  # document the question is about; the cluster for error bars

    @property
    def answerable(self) -> bool:
        return self.category in ANSWERABLE


def load(path: Path = QUESTIONS) -> list[Question]:
    with path.open(encoding="utf-8") as f:
        return [Question(**json.loads(line)) for line in f if line.strip()]


def expected_split(questions: list[Question]) -> dict[str, str]:
    """Within each category, order by sha256(id); the first 40% are dev, the rest test."""
    out = {}
    for cat in CATEGORIES:
        items = sorted((q for q in questions if q.category == cat), key=lambda q: hashlib.sha256(q.id.encode()).hexdigest())
        n_dev = round(len(items) * DEV_SHARE)
        for i, q in enumerate(items):
            out[q.id] = "dev" if i < n_dev else "test"
    return out


def validate(questions: list[Question], passages: dict[str, corpus.Passage] | None = None) -> list[str]:
    """Return a list of problems; empty means the set is consistent with the corpus."""
    passages = passages if passages is not None else corpus.load()
    doc_ids = {p.doc_id for p in passages.values()}
    problems = []
    seen = set()
    split = expected_split(questions)
    for q in questions:
        where = f"{q.id}:"
        if q.id in seen:
            problems.append(f"{where} duplicate id")
        seen.add(q.id)
        if q.category not in CATEGORIES:
            problems.append(f"{where} unknown category {q.category}")
        if q.kind not in KINDS:
            problems.append(f"{where} unknown kind {q.kind}")
        if q.split != split.get(q.id):
            problems.append(f"{where} split {q.split} does not follow the hash rule")
        if q.topic not in doc_ids:
            problems.append(f"{where} unknown topic {q.topic}")
        for pid in q.gold + q.distractors:
            if pid not in passages:
                problems.append(f"{where} unknown passage {pid}")
        if q.answerable:
            if not q.gold:
                problems.append(f"{where} answerable question without gold passages")
            if not q.answers or not all(q.answers):
                problems.append(f"{where} answerable question without answer aliases")
            if q.kind not in ("text", "yesno"):
                problems.append(f"{where} answerable question with kind {q.kind}")
            if q.kind == "yesno" and q.answers not in ([["yes"]], [["no"]]):
                problems.append(f"{where} yes/no question must answer yes or no")
        else:
            if q.gold:
                problems.append(f"{where} {q.category} question has gold passages")
            if q.kind != q.category:
                problems.append(f"{where} kind must equal category for {q.category}")
        if set(q.gold) & set(q.distractors):
            problems.append(f"{where} passage is both gold and distractor")
    return problems
