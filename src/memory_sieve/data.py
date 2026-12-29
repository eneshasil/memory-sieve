"""Cases (a message and its retrieved candidates) and their labels."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Candidate:
    n: int  # 1-based search rank; the only identifier the model may return
    source: str
    title: str
    text: str


@dataclass(frozen=True)
class Case:
    id: str
    message: str
    candidates: tuple[Candidate, ...]

    def top(self, k: int) -> tuple[Candidate, ...]:
        return self.candidates[:k]


@dataclass(frozen=True)
class Label:
    must: frozenset[str]  # the answer needs at least one of these
    ok: frozenset[str]  # related: not noise if delivered
    none: bool  # the message justifies no note at all


def load_cases(folder: Path, split: str) -> list[Case]:
    rows = json.loads((folder / f"{split}.cases.json").read_text(encoding="utf-8"))
    return [
        Case(
            row["id"],
            row["message"],
            tuple(Candidate(c["n"], c["source"], c["title"], c["text"]) for c in row["candidates"]),
        )
        for row in rows
    ]


def load_labels(folder: Path, split: str) -> dict[str, Label]:
    rows = json.loads((folder / f"{split}.labels.json").read_text(encoding="utf-8"))
    return {r["id"]: Label(frozenset(r["must"]), frozenset(r["ok"]), r["none"]) for r in rows}
