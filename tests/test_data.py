from collections import Counter

from grounded_eval import contexts, corpus, data


def test_question_set_is_consistent_with_corpus():
    assert data.validate(data.load()) == []


def test_sizes_and_split():
    qs = data.load()
    assert len(qs) == 200
    assert Counter(q.category for q in qs) == {"single": 110, "multi": 25, "superseded": 20, "unanswerable": 32, "false_premise": 13}
    assert Counter(q.split for q in qs) == {"dev": 80, "test": 120}
    for cat in data.CATEGORIES:
        dev = sum(q.split == "dev" for q in qs if q.category == cat)
        assert dev == round(sum(q.category == cat for q in qs) * data.DEV_SHARE)


def test_every_context_holds_its_support_and_is_stable():
    passages = corpus.load()
    index = contexts.BM25(passages)
    for q in data.load():
        ctx = contexts.build(q, passages, index)
        assert len(ctx) >= contexts.K and len(set(ctx)) == len(ctx)
        assert set(q.gold) <= set(ctx), q.id
        assert set(q.distractors) <= set(ctx), q.id
        assert ctx == contexts.build(q, passages, index)


def test_gold_passages_are_not_always_first():
    passages = corpus.load()
    index = contexts.BM25(passages)
    firsts = [contexts.build(q, passages, index)[0] in q.gold for q in data.load() if q.gold]
    assert 0.1 < sum(firsts) / len(firsts) < 0.6


def test_validate_catches_problems():
    q = data.load()[0]
    bad = data.Question(**{**q.__dict__, "gold": ["no-such#passage"]})
    assert any("unknown passage" in p for p in data.validate([bad]))


TEST_SPLIT_SHA256 = "4ae8f843b7631731863825cd539cbd5a07fed1bbd848545b9eff489947511109"


def test_held_back_questions_have_not_changed():
    """The 120 test questions were fixed before any model was run. Changing them breaks this test on purpose."""
    import hashlib
    import json

    lines = [line for line in data.QUESTIONS.read_text(encoding="utf-8").splitlines(keepends=True) if json.loads(line)["split"] == "test"]
    assert hashlib.sha256("".join(lines).encode()).hexdigest() == TEST_SPLIT_SHA256
