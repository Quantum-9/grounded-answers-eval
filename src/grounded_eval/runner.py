"""Run a backend over a split and save the raw replies. Grading happens later, from the saved replies,
so a change to the grader never needs a model to be run again."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from . import contexts, corpus, data
from .backends import Backend, BudgetExceeded
from .prompt import PROMPT_VERSION


def run(backend: Backend, split: str, out: Path, limit: int | None = None) -> int:
    passages = corpus.load()
    index = contexts.BM25(passages)
    qs = [q for q in data.load() if split == "all" or q.split == split]
    if limit:
        qs = qs[:limit]
    done = set()
    if out.exists():
        for line in out.read_text().splitlines():
            row = json.loads(line)
            if row["model"] == backend.name and row["prompt_version"] == PROMPT_VERSION:
                done.add(row["id"])
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with out.open("a", encoding="utf-8") as f:
        for i, q in enumerate(qs, 1):
            if q.id in done:
                continue
            ctx_ids = contexts.build(q, passages, index)
            try:
                r = backend.answer(q, [passages[p] for p in ctx_ids])
            except BudgetExceeded as e:
                print(str(e), file=sys.stderr)
                break
            row = {
                "id": q.id, "split": q.split, "category": q.category, "model": backend.name,
                "prompt_version": PROMPT_VERSION, "context": ctx_ids, "reply": r.text,
                "seconds": round(r.seconds, 2), "tokens_in": r.tokens_in, "tokens_out": r.tokens_out,
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            print(f"[{i}/{len(qs)}] {q.id} {r.seconds:.1f}s", file=sys.stderr)
    return n


def load_results(paths: list[Path]) -> list[dict]:
    rows = []
    for p in paths:
        rows += [json.loads(line) for line in Path(p).read_text().splitlines() if line.strip()]
    return rows
