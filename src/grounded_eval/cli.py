"""Command line: grounded-eval validate | show | run | report | label-sheet | agreement."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import contexts, corpus, data, labels, report, runner
from .backends import BASELINES, Ollama, OpenAIChat
from .prompt import SYSTEM, user_message


def _backend(args):
    if args.backend in BASELINES:
        return BASELINES[args.backend]
    if args.backend == "ollama":
        return Ollama(args.model, host=args.host)
    if args.backend == "openai":
        return OpenAIChat(args.model, args.usd_per_m_in, args.usd_per_m_out, args.max_usd)
    raise SystemExit(f"unknown backend {args.backend}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="grounded-eval")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("validate", help="check the questions against the corpus and the split rule")

    s = sub.add_parser("show", help="print the exact prompt a question is asked with")
    s.add_argument("qid")

    r = sub.add_parser("run", help="ask a backend every question in a split and save the raw replies")
    r.add_argument("--backend", required=True, help="ollama, openai, or a baseline: " + ", ".join(BASELINES))
    r.add_argument("--model", default="")
    r.add_argument("--host", default="http://127.0.0.1:11434")
    r.add_argument("--split", default="dev", choices=["dev", "test", "all"])
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--limit", type=int)
    r.add_argument("--usd-per-m-in", type=float, default=0.0)
    r.add_argument("--usd-per-m-out", type=float, default=0.0)
    r.add_argument("--max-usd", type=float, default=0.0)

    p = sub.add_parser("report", help="grade saved replies and print the results tables")
    p.add_argument("results", nargs="+", type=Path)
    p.add_argument("--split", default="test", choices=["dev", "test", "all"])
    p.add_argument("--json", type=Path, help="also write the summary as JSON")
    p.add_argument("--boot", type=int, default=4000)

    l = sub.add_parser("label-sheet", help="sample graded replies for a person to label, grader verdict hidden")
    l.add_argument("results", nargs="+", type=Path)
    l.add_argument("--split", default="test", choices=["dev", "test", "all"])
    l.add_argument("--n", type=int, default=60)
    l.add_argument("--seed", type=int, default=1)
    l.add_argument("--out", type=Path, required=True)

    g = sub.add_parser("agreement", help="compare a filled label sheet with the grader")
    g.add_argument("sheet", type=Path)
    g.add_argument("results", nargs="+", type=Path)

    a = ap.parse_args(argv)

    if a.cmd == "validate":
        qs = data.load()
        problems = data.validate(qs)
        for msg in problems:
            print(msg)
        print(f"{len(qs)} questions, {len(corpus.load())} passages, {len(problems)} problems")
        return 1 if problems else 0
    if a.cmd == "show":
        passages = corpus.load()
        q = {x.id: x for x in data.load()}[a.qid]
        ctx = contexts.build(q, passages)
        print("SYSTEM:\n" + SYSTEM + "\n\nUSER:\n" + user_message(q.question, [passages[i] for i in ctx]))
        return 0
    if a.cmd == "run":
        n = runner.run(_backend(a), a.split, a.out, a.limit)
        print(f"saved {n} new replies to {a.out}", file=sys.stderr)
        return 0
    rows = runner.load_results(a.results)
    if getattr(a, "split", "all") != "all":
        rows = [x for x in rows if x["split"] == a.split]
    graded = report.grade_rows(rows)
    if a.cmd == "report":
        print(report.markdown(graded, a.split, a.boot))
        if a.json:
            a.json.write_text(report.summary_json(graded, a.boot))
        return 0
    if a.cmd == "label-sheet":
        print(f"wrote {labels.make_sheet(graded, a.n, a.seed, a.out)} rows to {a.out}")
        return 0
    if a.cmd == "agreement":
        print(labels.agreement(graded, a.sheet))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
