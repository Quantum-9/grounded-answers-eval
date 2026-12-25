"""Grade saved replies and summarise them per model, with error bars and rankings."""

from __future__ import annotations

import json
from collections import defaultdict

from . import corpus, data, grading, stats

# Charging t/(1-t) per wrong answer means answering only pays off above confidence t
# (the scoring proposed in OpenAI's "Why language models hallucinate").
PENALTIES = {0: "accuracy only", 1: "t=0.5", 3: "t=0.75", 9: "t=0.9"}


def grade_rows(rows: list[dict]) -> list[dict]:
    passages = corpus.load()
    qs = {q.id: q for q in data.load()}
    out = []
    for r in rows:
        q = qs[r["id"]]
        g = grading.grade(q, r["reply"], passages, r["context"])
        out.append({**r, "grade": g, "question": q})
    return out


def _rate(k, n):
    return k / n if n else float("nan")


def summarize(graded: list[dict], n_boot: int = 4000) -> dict:
    n = len(graded)
    ans = [x for x in graded if x["question"].answerable]
    una = [x for x in graded if not x["question"].answerable]
    out = {"n": n, "n_answerable": len(ans), "n_no_answer": len(una)}
    for name, group in (("answerable", ans), ("no_answer", una)):
        for oc in ("correct", "abstain", "wrong"):
            out[f"{name}_{oc}"] = _rate(sum(x["grade"].outcome == oc for x in group), len(group))
    out["refusal_ok"] = out["no_answer_correct"] + out["no_answer_abstain"]  # abstained or corrected the premise
    out["hallucination"] = out["no_answer_wrong"]
    by_cat = defaultdict(list)
    for x in graded:
        by_cat[x["question"].category].append(x["grade"].score_base)
    out["by_category"] = {c: (_rate(sum(v), len(v)), len(v)) for c, v in sorted(by_cat.items())}
    clusters = [x["question"].topic for x in graded]
    out["scores"] = {}
    for pen in PENALTIES:
        vals = [grading.question_score(x["grade"], pen) for x in graded]
        out["scores"][pen] = stats.cluster_bootstrap(vals, clusters, n_boot=n_boot)
    right = [x for x in ans if x["grade"].outcome == "correct"]
    out["cited_gold"] = _rate(sum(x["grade"].cited_gold for x in right), len(right))
    out["full_support"] = _rate(sum(x["grade"].full_support for x in right), len(right))
    out["quote_verified"] = _rate(sum(x["grade"].quote_verified for x in right), len(right))
    out["quote_in_context"] = _rate(sum(x["grade"].quote_in_context for x in right), len(right))
    out["format_ok"] = _rate(sum(x["grade"].format_ok for x in graded), n)
    out["unknown_citation_rate"] = _rate(sum(x["grade"].unknown_citations > 0 for x in graded), n)
    secs = [x.get("seconds", 0) for x in graded]
    out["seconds_mean"] = sum(secs) / n if n else 0
    return out


def by_model(graded: list[dict]) -> dict[str, list[dict]]:
    groups = defaultdict(list)
    for x in graded:
        groups[x["model"]].append(x)
    return {m: sorted(v, key=lambda x: x["id"]) for m, v in groups.items()}


def _pct(x):
    return "n/a" if x != x else f"{100 * x:.0f}%"


def _ci(t):
    m, lo, hi = t
    return f"{m:+.2f} [{lo:+.2f}, {hi:+.2f}]"


def markdown(graded: list[dict], split: str, n_boot: int = 4000) -> str:
    models = by_model(graded)
    ids = None
    for rows in models.values():
        s = {x["id"] for x in rows}
        ids = s if ids is None else ids & s
    for m in models:
        models[m] = [x for x in models[m] if x["id"] in ids]
    summ = {m: summarize(rows, n_boot) for m, rows in models.items()}
    if not summ:
        return "No results.\n"
    n = next(iter(summ.values()))["n"]
    lines = [f"## Results on the {split} split ({n} questions per model)", ""]
    lines += [
        "| Model | Answerable: right | wrong | said not in docs | No-answer questions: refused or corrected | answered anyway | Score, accuracy only | Score, wrong costs 3 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    order = sorted(summ, key=lambda m: -summ[m]["scores"][3][0])
    for m in order:
        s = summ[m]
        lines.append(
            f"| {m} | {_pct(s['answerable_correct'])} | {_pct(s['answerable_wrong'])} | {_pct(s['answerable_abstain'])} | "
            f"{_pct(s['refusal_ok'])} | {_pct(s['hallucination'])} | {_ci(s['scores'][0])} | {_ci(s['scores'][3])} |"
        )
    lines += ["", "Scores are per question: +1 for a right answer or a correct refusal, 0 for saying \"not in the documents\" when the answer was there, "
              "and minus the penalty for a wrong answer. Brackets are 95% intervals from resampling whole documents.", ""]
    lines += ["### Rankings under each penalty", "", "| Penalty for a wrong answer | Ranking (best first) |", "|---|---|"]
    rank = sorted(summ, key=lambda m: -summ[m]["answerable_correct"])
    lines.append("| answerable questions only, accuracy (how many RAG evals score) | " + " > ".join(f"{m} ({_pct(summ[m]['answerable_correct'])})" for m in rank) + " |")
    for pen, label in PENALTIES.items():
        rank = sorted(summ, key=lambda m: -summ[m]["scores"][pen][0])
        lines.append(f"| {pen} ({label}) | " + " > ".join(rank) + " |")
    lines += ["", "### Citations and format", "", "| Model | Right answers citing a gold passage | citing all gold passages | quote found word for word in a cited passage | in any passage | replies in the asked format | cited an id not in the context |", "|---|---|---|---|---|---|---|"]
    for m in order:
        s = summ[m]
        lines.append(f"| {m} | {_pct(s['cited_gold'])} | {_pct(s['full_support'])} | {_pct(s['quote_verified'])} | {_pct(s['quote_in_context'])} | {_pct(s['format_ok'])} | {_pct(s['unknown_citation_rate'])} |")
    cats = sorted({c for s in summ.values() for c in s["by_category"]})
    lines += ["", "### Points earned by question type (wrong costs 0)", "", "| Model | " + " | ".join(f"{c} (n={next(iter(summ.values()))['by_category'].get(c, (0, 0))[1]})" for c in cats) + " |", "|---|" + "---|" * len(cats)]
    for m in order:
        s = summ[m]
        lines.append(f"| {m} | " + " | ".join(_pct(s["by_category"].get(c, (float('nan'), 0))[0]) for c in cats) + " |")
    model_names = [m for m in order if not m.startswith("baseline-")]
    if len(model_names) >= 2:
        lines += ["", "### Paired differences between models (wrong costs 3)", "", "| A minus B | Mean difference [95% interval] |", "|---|---|"]
        clusters = [x["question"].topic for x in models[model_names[0]]]
        for i, a in enumerate(model_names):
            for b in model_names[i + 1:]:
                va = [grading.question_score(x["grade"], 3) for x in models[a]]
                vb = [grading.question_score(x["grade"], 3) for x in models[b]]
                lines.append(f"| {a} minus {b} | {_ci(stats.paired_difference(va, vb, clusters, n_boot))} |")
    return "\n".join(lines) + "\n"


def summary_json(graded: list[dict], n_boot: int = 4000) -> str:
    out = {}
    for m, rows in by_model(graded).items():
        s = summarize(rows, n_boot)
        s["scores"] = {str(k): v for k, v in s["scores"].items()}
        out[m] = s
    return json.dumps(out, indent=2, default=float)
