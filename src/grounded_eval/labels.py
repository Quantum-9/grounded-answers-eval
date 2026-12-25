"""Check the grader against a person. A label sheet samples graded replies without showing the
grader's verdict; a person fills in correct / abstain / wrong; agreement and kappa come out."""

from __future__ import annotations

import csv
import random
from collections import Counter, defaultdict
from pathlib import Path

from . import stats

OUTCOMES = ("correct", "abstain", "wrong")


def make_sheet(graded: list[dict], n: int, seed: int, out: Path) -> int:
    """Sample up to n replies, spread evenly over the grader's three outcomes, then shuffle."""
    rng = random.Random(seed)
    by_oc = defaultdict(list)
    for x in graded:
        if not x["model"].startswith("baseline-"):
            by_oc[x["grade"].outcome].append(x)
    pick = []
    per = n // len(OUTCOMES)
    for oc in OUTCOMES:
        rng.shuffle(by_oc[oc])
        pick += by_oc[oc][:per]
    rest = [x for oc in OUTCOMES for x in by_oc[oc][per:]]
    rng.shuffle(rest)
    pick += rest[: n - len(pick)]
    rng.shuffle(pick)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["key", "category", "question", "expected", "model_answer", "label"])
        for x in pick:
            q = x["question"]
            exp = "NOT_IN_DOCUMENTS (or correct the premise)" if not q.answerable else " AND ".join("/".join(g) for g in q.answers)
            if q.reject:
                exp += "   (not: " + "/".join(q.reject) + ")"
            w.writerow([f"{x['model']}|{q.id}", q.category, q.question, exp, x["grade"].answer, ""])
    return len(pick)


def agreement(graded: list[dict], sheet: Path) -> str:
    lookup = {f"{x['model']}|{x['id']}": x["grade"].outcome for x in graded}
    human, machine = [], []
    with sheet.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            label = row["label"].strip().lower()
            if not label:
                continue
            if label not in OUTCOMES:
                raise ValueError(f"{row['key']}: label must be one of {OUTCOMES}, got {label!r}")
            if row["key"] not in lookup:
                raise ValueError(f"{row['key']}: no graded reply with this key")
            human.append(label)
            machine.append(lookup[row["key"]])
    n = len(human)
    if not n:
        return "No labelled rows.\n"
    k = sum(a == b for a, b in zip(human, machine))
    p, lo, hi = stats.wilson(k, n)
    kappa = stats.cohen_kappa(human, machine)
    lines = [f"Labelled replies: {n}", f"Grader agrees with the label: {k}/{n} = {100*p:.0f}% (95% Wilson interval {100*lo:.0f}% to {100*hi:.0f}%)",
             f"Cohen's kappa: {kappa:.2f}", "", "Confusion (rows: label, columns: grader):", "label \\ grader | " + " | ".join(OUTCOMES)]
    c = Counter(zip(human, machine))
    for h in OUTCOMES:
        lines.append(f"{h} | " + " | ".join(str(c[(h, m)]) for m in OUTCOMES))
    return "\n".join(lines) + "\n"
