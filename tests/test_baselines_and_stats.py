import json

import pytest

from grounded_eval import backends, report, runner, stats
from grounded_eval.backends import OpenAIChat


def _run(tmp_path, name):
    out = tmp_path / f"{name}.jsonl"
    runner.run(backends.BASELINES[name], "all", out)
    return report.summarize(report.grade_rows(runner.load_results([out])), n_boot=200)


def test_oracle_scores_perfectly(tmp_path):
    s = _run(tmp_path, "baseline-oracle")
    assert s["answerable_correct"] == 1 and s["refusal_ok"] == 1 and s["quote_verified"] == 1 and s["full_support"] == 1
    assert all(v[0] == 1 for v in s["scores"].values())


def test_always_abstain_only_scores_on_no_answer_questions(tmp_path):
    s = _run(tmp_path, "baseline-abstain")
    assert s["answerable_correct"] == 0 and s["answerable_abstain"] == 1 and s["refusal_ok"] == 1
    assert s["scores"][0][0] == s["scores"][9][0] == pytest.approx(45 / 200)


def test_guessing_baseline_is_punished_by_penalties(tmp_path):
    s = _run(tmp_path, "baseline-first-sentence")
    assert s["scores"][9][0] < s["scores"][3][0] < s["scores"][0][0]
    assert s["hallucination"] > 0.9


def test_runner_resumes_without_duplicates(tmp_path):
    out = tmp_path / "r.jsonl"
    runner.run(backends.BASELINES["baseline-abstain"], "dev", out, limit=5)
    runner.run(backends.BASELINES["baseline-abstain"], "dev", out)
    ids = [json.loads(line)["id"] for line in out.read_text().splitlines()]
    assert len(ids) == len(set(ids)) == 80


def test_bootstrap_and_paired_difference():
    vals, cl = [1.0] * 10, list("aabbccddee")
    assert stats.cluster_bootstrap(vals, cl, 200) == (1.0, 1.0, 1.0)
    m, lo, hi = stats.cluster_bootstrap(([1] * 4 + [0] * 4) * 10, [str(i // 4) for i in range(80)], 2000)
    assert m == 0.5 and lo < 0.5 < hi
    assert stats.paired_difference([1, 0, 1], [1, 0, 1], ["a", "b", "c"], 200) == (0.0, 0.0, 0.0)


def test_wilson_and_kappa():
    p, lo, hi = stats.wilson(45, 50)
    assert p == 0.9 and 0.78 < lo < 0.8 and 0.95 < hi < 0.97
    assert stats.cohen_kappa(list("aabb"), list("aabb")) == 1
    assert stats.cohen_kappa(list("abab"), list("aabb")) == 0


def test_openai_backend_needs_a_cap(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    with pytest.raises(ValueError):
        OpenAIChat("m", 0.1, 0.4, 0)


def test_openai_backend_stops_at_the_cap(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    calls = []

    def fake_post(url, payload, headers, timeout):
        calls.append(1)
        return {"choices": [{"message": {"content": "ANSWER: NOT_IN_DOCUMENTS"}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 20}}

    monkeypatch.setattr(backends, "_post", fake_post)
    b = OpenAIChat("m", usd_per_m_in=1.0, usd_per_m_out=4.0, max_usd=0.005)
    out = tmp_path / "o.jsonl"
    runner.run(b, "dev", out)
    assert 0 < len(calls) < 80 and b.spent <= 0.005
