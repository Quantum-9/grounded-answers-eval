"""Load the fixed document set and split it into citable passages.

Each document is a Markdown file with a small front matter block (id, title,
effective date). Each `## ` section is one passage, cited as `doc-id#section-slug`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parents[2] / "corpus"


@dataclass(frozen=True)
class Passage:
    pid: str
    doc_id: str
    doc_title: str
    effective: str
    heading: str
    text: str

    def render(self) -> str:
        """The passage as the model sees it: id, source, date, heading, text."""
        return f"[{self.pid}] {self.doc_title} (effective {self.effective}) > {self.heading}\n{self.text}"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _parse(path: Path) -> list[Passage]:
    raw = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        raise ValueError(f"{path.name}: missing front matter")
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines())
    for key in ("id", "title", "effective"):
        if key not in meta:
            raise ValueError(f"{path.name}: front matter lacks {key}")
    if meta["id"] != path.stem:
        raise ValueError(f"{path.name}: id {meta['id']!r} does not match file name")
    passages = []
    for block in re.split(r"^## ", m.group(2), flags=re.M)[1:]:
        heading, _, body = block.partition("\n")
        text = " ".join(body.split())
        if not text:
            raise ValueError(f"{path.name}: empty section {heading!r}")
        passages.append(
            Passage(f"{meta['id']}#{slug(heading)}", meta["id"], meta["title"], meta["effective"], heading.strip(), text)
        )
    return passages


def load(corpus_dir: Path = CORPUS_DIR) -> dict[str, Passage]:
    out: dict[str, Passage] = {}
    for path in sorted(corpus_dir.glob("*.md")):
        for p in _parse(path):
            if p.pid in out:
                raise ValueError(f"duplicate passage id {p.pid}")
            out[p.pid] = p
    return out
