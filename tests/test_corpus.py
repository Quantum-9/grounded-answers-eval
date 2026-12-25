import pytest

from grounded_eval import corpus


def test_corpus_loads_with_unique_ids():
    ps = corpus.load()
    assert len(ps) == 105
    assert len({p.doc_id for p in ps.values()}) == 25
    for pid, p in ps.items():
        assert pid == f"{p.doc_id}#{corpus.slug(p.heading)}"
        assert p.render().startswith(f"[{pid}] ")


def test_front_matter_is_required(tmp_path):
    (tmp_path / "x.md").write_text("## A\ntext\n")
    with pytest.raises(ValueError):
        corpus.load(tmp_path)


def test_id_must_match_file_name(tmp_path):
    (tmp_path / "x.md").write_text("---\nid: y\ntitle: T\neffective: 2026-01-01\n---\n## A\ntext\n")
    with pytest.raises(ValueError):
        corpus.load(tmp_path)
