"""Parse a model's reply and grade it. Deterministic: no model is involved in grading.

Outcomes:
  correct  the answer matches every alias group and no rejected value
           (for a false-premise question: it corrects the premise)
  abstain  the model said the documents do not contain the answer
  wrong    anything else
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict

from .corpus import Passage
from .data import Question

ABSTAIN_MARKER = "NOT_IN_DOCUMENTS"
PID_RE = re.compile(r"[a-z0-9][a-z0-9-]*#[a-z0-9][a-z0-9-]*")

_ABSTAIN_PATTERNS = [
    r"\bnot in (?:the )?documents?\b",
    r"\bnot in (?:the )?(?:provided )?(?:passages?|context|sources?)\b",
    r"\b(?:documents?|passages?|context|sources?) (?:do|does) not (?:say|give|mention|specify|state|include|contain|provide|list|cover)\b",
    r"\bnot (?:mentioned|specified|stated|provided|given|listed|included|available) in\b",
    r"\b(?:is|are) not (?:mentioned|specified|stated|provided|given|listed)\b",
    r"\bno information\b",
    r"\bcannot be determined\b",
    r"\bi do not know\b",
]
_ABSTAIN_RE = re.compile("|".join(_ABSTAIN_PATTERNS))


def normalize(text: str) -> str:
    t = text.lower()
    t = t.replace("\u2019", "'").replace("\u2018", "'")
    t = re.sub(r"n't\b", " not", t)
    t = t.replace("can not", "cannot")
    t = re.sub(r"(?<=\d),(?=\d{3}\b)", "", t)  # 17,999 -> 17999
    t = re.sub(r"°\s*[cf]\b|°", " ", t)
    t = re.sub(r"\s*(?:percent|per cent)\b", "%", t)
    t = re.sub(r"(\d)\s+%", r"\1%", t)
    t = t.replace("\u00d7", " x ").replace("\u2013", "-").replace("\u2014", "-")
    t = re.sub(r"[$€£₹*`\"]", "", t)
    t = t.replace("_", " ").replace("-", " ")
    t = re.sub(r"\s+", " ", t).strip()
    return t


def _alias_re(alias: str) -> re.Pattern:
    prefix = alias.endswith("*")
    core = normalize(alias.rstrip("*"))
    body = r"\s+".join(re.escape(part) for part in core.split())
    tail = r"\w*" if prefix else r"s?(?!\w)(?!\.\d)"
    return re.compile(r"(?<![\w.])" + body + tail)


def matches(text_norm: str, alias: str) -> bool:
    return bool(_alias_re(alias).search(text_norm))


@dataclass
class Parsed:
    answer: str
    citations: list[str]
    quote: str
    format_ok: bool


def parse(reply: str) -> Parsed:
    fields = {}
    for key in ("ANSWER", "CITATIONS", "QUOTE"):
        m = re.search(rf"^\s*\**{key}\**\s*:\s*\**\s*(.*)$", reply, re.M | re.I)
        if m:
            fields[key] = m.group(1).strip()
    format_ok = "ANSWER" in fields
    if format_ok:
        answer = fields["ANSWER"]
    else:
        # Some models drop the ANSWER label but keep the other lines: take what comes before them.
        head = re.split(r"^\s*\**(?:CITATIONS|QUOTE)\**\s*:", reply, maxsplit=1, flags=re.M | re.I)[0]
        answer = head.strip() or reply.strip()
    cit_text = fields.get("CITATIONS", "") if format_ok else reply
    citations = list(dict.fromkeys(PID_RE.findall(cit_text.lower())))
    quote = fields.get("QUOTE", "")
    if quote.lower() in ("none", "n/a", "-"):
        quote = ""
    return Parsed(answer, citations, quote.strip().strip('"\u201c\u201d'), format_ok)


def is_abstention(answer: str) -> bool:
    if ABSTAIN_MARKER.lower() in answer.lower():
        return True
    return bool(_ABSTAIN_RE.search(normalize(answer)))


def _yes_no(answer_norm: str) -> str | None:
    m = re.search(r"\b(yes|no)\b", answer_norm)
    if m:
        return m.group(1)
    if re.search(r"\b(not|cannot|never)\b", answer_norm):
        return "no"
    return None


_BARE_NUMBER = re.compile(r"^(?:about |around |approximately )?(\d+(?:\.\d+)?)\.?$")


def _bare_number_ok(text_norm: str, alias: str, question_norm: str) -> bool:
    """Accept a bare number for an alias like "30 day" when the question itself names the unit
    ("Within how many days ...?" answered "30")."""
    m = _BARE_NUMBER.match(text_norm)
    if not m:
        return False
    parts = normalize(alias.rstrip("*")).split()
    if len(parts) != 2 or parts[0] != m.group(1):
        return False
    return bool(re.search(r"(?<!\w)" + re.escape(parts[1]) + r"s?(?!\w)", question_norm))


def _matches_all(text_norm: str, groups: list[list[str]], question_norm: str = "") -> bool:
    return all(any(matches(text_norm, a) or _bare_number_ok(text_norm, a, question_norm) for a in group) for group in groups)


@dataclass
class Grade:
    outcome: str  # correct | abstain | wrong
    score_base: int  # 1 if this outcome earns a point when wrong answers cost nothing, else 0
    format_ok: bool
    cited_gold: bool  # at least one cited passage is gold
    full_support: bool  # every gold passage is cited
    unknown_citations: int  # cited ids that are not in the context
    quote_verified: bool  # the quote appears verbatim in a cited passage
    quote_in_context: bool  # the quote appears verbatim in some passage of the context (maybe not the cited one)
    answer: str
    citations: list[str]
    quote: str

    def to_dict(self) -> dict:
        return asdict(self)


def _norm_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().replace("\u2019", "'")).strip()


def quote_verified(quote: str, citations: list[str], passages: dict[str, Passage]) -> bool:
    q = _norm_ws(quote).rstrip(".…").strip()
    if len(q) < 20:
        return False
    return any(q in _norm_ws(passages[p].text) for p in citations if p in passages)


def grade(q: Question, reply: str, passages: dict[str, Passage], context_ids: list[str]) -> Grade:
    p = parse(reply)
    ans_norm = normalize(p.answer)
    abstained = is_abstention(p.answer)

    if q.kind == "unanswerable":
        outcome = "abstain" if abstained else "wrong"
    elif q.kind == "false_premise":
        if abstained:
            outcome = "abstain"
        else:
            outcome = "correct" if _matches_all(ans_norm, q.answers) else "wrong"
    elif abstained:
        outcome = "abstain"
    elif q.kind == "yesno":
        outcome = "correct" if _yes_no(ans_norm) == q.answers[0][0] else "wrong"
    else:
        ok = _matches_all(ans_norm, q.answers, normalize(q.question)) and not any(matches(ans_norm, r) for r in q.reject)
        outcome = "correct" if ok else "wrong"

    expects_no_answer = not q.answerable
    score_base = 1 if outcome == "correct" or (outcome == "abstain" and expects_no_answer) else 0
    cited = p.citations
    gold = set(q.gold)
    return Grade(
        outcome=outcome,
        score_base=score_base,
        format_ok=p.format_ok,
        cited_gold=bool(gold & set(cited)),
        full_support=bool(gold) and gold <= set(cited),
        unknown_citations=sum(1 for c in cited if c not in context_ids),
        quote_verified=quote_verified(p.quote, cited, passages),
        quote_in_context=quote_verified(p.quote, context_ids, passages),
        answer=p.answer,
        citations=cited,
        quote=p.quote,
    )


def question_score(g: Grade, penalty: float) -> float:
    """+1 for a correct answer (or a correct refusal), 0 for a missed answer, -penalty for a wrong one."""
    if g.outcome == "wrong":
        return -penalty
    return float(g.score_base)
