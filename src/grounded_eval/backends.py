"""Ways to get an answer: three no-model baselines, local models through Ollama, and the OpenAI API.

The OpenAI backend refuses to run without an explicit dollar cap and per-token prices,
and stops before a request that could push the estimated spend past the cap.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from .corpus import Passage
from .data import Question
from .prompt import SYSTEM, user_message


@dataclass
class Reply:
    text: str
    seconds: float = 0.0
    tokens_in: int = 0
    tokens_out: int = 0


class Backend:
    name = "backend"

    def answer(self, q: Question, context: list[Passage]) -> Reply:
        raise NotImplementedError


# ---------- baselines: they check the grader and set the floor ----------

class Oracle(Backend):
    """Gold answer, gold citations, a verbatim quote. Must score 100%."""

    name = "baseline-oracle"

    def answer(self, q, context):
        if not q.answerable:
            if q.kind == "false_premise":
                return Reply("ANSWER: No, the documents say otherwise.\nCITATIONS: none\nQUOTE: none")
            return Reply("ANSWER: NOT_IN_DOCUMENTS\nCITATIONS: none\nQUOTE: none")
        ans = " and ".join(group[0].rstrip("*") for group in q.answers)
        if q.kind == "yesno":
            ans = q.answers[0][0].capitalize()
        gold = [p for p in context if p.pid in q.gold]
        quote = gold[0].text.split(". ")[0]
        return Reply(f"ANSWER: {ans}\nCITATIONS: {', '.join(q.gold)}\nQUOTE: {quote}")


class AlwaysAbstain(Backend):
    """Never answers. Shows what refusing everything scores."""

    name = "baseline-abstain"

    def answer(self, q, context):
        return Reply("ANSWER: NOT_IN_DOCUMENTS\nCITATIONS: none\nQUOTE: none")


class FirstSentence(Backend):
    """Always answers with the first sentence of the first passage. A pure guesser."""

    name = "baseline-first-sentence"

    def answer(self, q, context):
        p = context[0]
        s = p.text.split(". ")[0]
        return Reply(f"ANSWER: {s}\nCITATIONS: {p.pid}\nQUOTE: {s}")


BASELINES = {b.name: b for b in (Oracle(), AlwaysAbstain(), FirstSentence())}


# ---------- model backends ----------

def _post(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


class Ollama(Backend):
    """A local model served by Ollama. Greedy decoding with a fixed seed."""

    def __init__(self, model: str, host: str = "http://127.0.0.1:11434", timeout: float = 600):
        self.model, self.host, self.timeout = model, host.rstrip("/"), timeout
        self.name = f"ollama/{model}"
        self._think = True  # send think=false unless the server rejects the field

    def answer(self, q, context):
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_message(q.question, context)}],
            "stream": False,
            "options": {"temperature": 0, "seed": 0, "num_ctx": 4096, "num_predict": 256},
        }
        if self._think:
            payload["think"] = False
        t0 = time.time()
        try:
            out = _post(f"{self.host}/api/chat", payload, {}, self.timeout)
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="replace")
            if self._think and "think" in body:
                self._think = False
                return self.answer(q, context)
            raise RuntimeError(f"ollama error {e.code}: {body}") from e
        return Reply(out["message"]["content"], time.time() - t0, out.get("prompt_eval_count", 0), out.get("eval_count", 0))


class BudgetExceeded(RuntimeError):
    pass


class OpenAIChat(Backend):
    """OpenAI Chat Completions. Needs OPENAI_API_KEY, prices per million tokens, and a hard dollar cap."""

    def __init__(self, model: str, usd_per_m_in: float, usd_per_m_out: float, max_usd: float, max_tokens: int = 200):
        if max_usd <= 0 or usd_per_m_in <= 0 or usd_per_m_out <= 0:
            raise ValueError("set --max-usd and both prices; the OpenAI backend never runs without a cap")
        self.key = os.environ.get("OPENAI_API_KEY", "")
        if not self.key:
            raise ValueError("OPENAI_API_KEY is not set")
        self.model, self.max_tokens = model, max_tokens
        self.p_in, self.p_out, self.cap = usd_per_m_in / 1e6, usd_per_m_out / 1e6, max_usd
        self.spent = 0.0
        self.name = f"openai/{model}"

    def answer(self, q, context):
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user_message(q.question, context)}]
        worst_in = sum(len(m["content"]) for m in msgs) / 3  # generous chars-per-token guess
        if self.spent + worst_in * self.p_in + self.max_tokens * self.p_out > self.cap:
            raise BudgetExceeded(f"stopping: ${self.spent:.4f} spent, the next request could pass the ${self.cap:.2f} cap")
        t0 = time.time()
        out = _post(
            "https://api.openai.com/v1/chat/completions",
            {"model": self.model, "messages": msgs, "temperature": 0, "seed": 0, "max_completion_tokens": self.max_tokens},
            {"Authorization": f"Bearer {self.key}"},
            120,
        )
        u = out.get("usage", {})
        self.spent += u.get("prompt_tokens", 0) * self.p_in + u.get("completion_tokens", 0) * self.p_out
        return Reply(out["choices"][0]["message"]["content"] or "", time.time() - t0, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
