"""Run the sieve on a split and compare it with today's search.

    uv run --env-file .env python -m memory_sieve.evaluate run dev haiku-1
    uv run --env-file .env python -m memory_sieve.evaluate run-fast dev fast-1
    uv run --env-file .env python -m memory_sieve.evaluate report dev haiku-1

Reads the private folder in MEMORY_SIEVE_DATA; answers go to runs/ (gitignored).
"""

import json
import os
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

from anthropic.resources.messages import Messages

from memory_sieve.data import Candidate, Case, Label, load_cases, load_labels
from memory_sieve.fast import ask_all, decide
from memory_sieve.metrics import score
from memory_sieve.select import select

RUNS = Path("runs")


def watch_calls(log: list[dict]) -> None:
    """Record tokens and failure reasons, which select() deliberately hides."""
    real = Messages.parse

    def parse(self, **kwargs):
        try:
            response = real(self, **kwargs)
        except Exception as error:
            log.append({"error": type(error).__name__, "detail": str(error)[:200]})
            raise
        usage = response.usage
        log.append({"stop": response.stop_reason, "in": usage.input_tokens, "out": usage.output_tokens})
        return response

    Messages.parse = parse


def think(case: Case) -> dict:
    return {"selected": select(case)}


def fast(case: Case) -> dict:
    """Keep the raw answers: decide() can then change without new calls."""
    topic, relations = ask_all(case)
    return {"selected": decide(topic, relations), "topic": topic, "relations": relations}


def summary(calls: list[dict]) -> dict:
    errors = [c for c in calls if "error" in c]
    return {
        "calls": len(calls),
        "failed": len(errors),
        "in": sum(c.get("in", 0) for c in calls),
        "out": sum(c.get("out", 0) for c in calls),
        **(errors[0] if errors else {"stop": calls[-1]["stop"]}),
    }


def run(folder: Path, split: str, name: str, sieve=think) -> None:
    RUNS.mkdir(exist_ok=True)
    out = RUNS / f"{split}.{name}.json"
    if out.exists():
        sys.exit(f"{out} exists; pick another name")
    log: list[dict] = []
    watch_calls(log)
    rows = []
    for case in load_cases(folder, split):
        log.clear()
        start = time.perf_counter()
        result = sieve(case)
        rows.append({"id": case.id, **result, "seconds": time.perf_counter() - start, **summary(log)})
        if rows[-1].get("error") in ("AuthenticationError", "PermissionDeniedError", "BadRequestError"):
            sys.exit(f"stopped at {case.id}: {rows[-1]['error']}: {rows[-1]['detail']}")
    out.write_text(json.dumps(rows, indent=1), encoding="utf-8")


def with_judged(labels: dict[str, Label], folder: Path) -> dict[str, Label]:
    """Notes a judge found useful count as related, for both systems."""
    path = folder / "judged.json"
    judged = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    for key, useful in judged.items():
        case_id, source = key.split("|", 1)
        if useful and case_id in labels:
            labels[case_id] = replace(labels[case_id], ok=labels[case_id].ok | {source})
    return labels


def add_missing(case: Case, sources: list[str]) -> Case:
    """Today's search can deliver a note outside the candidate list; keep it countable."""
    known = {c.source for c in case.candidates}
    extra = [s for s in sources if s not in known]
    last = max((c.n for c in case.candidates), default=0)
    return replace(case, candidates=case.candidates + tuple(
        Candidate(last + i, s, "", "") for i, s in enumerate(extra, 1)))


def report(folder: Path, split: str, name: str) -> None:
    today = json.loads((folder / f"{split}.today.json").read_text(encoding="utf-8"))
    cases = [add_missing(c, today[c.id]) for c in load_cases(folder, split)]
    labels = with_judged(load_labels(folder, split), folder)
    rows = json.loads((RUNS / f"{split}.{name}.json").read_text(encoding="utf-8"))

    search = {c.id: [x.n for x in c.candidates if x.source in today[c.id]] for c in cases}
    answered = {r["id"]: r["selected"] for r in rows if r["selected"] is not None}
    print("search      ", score(cases, labels, search))
    print("sieve       ", score(cases, labels, {**search, **answered}), "(None -> search)")
    subset = [c for c in cases if c.id in answered]
    print(f"answered only, {len(subset)} messages")
    print("  search    ", score(subset, labels, search))
    print("  sieve     ", score(subset, labels, answered))

    print("no answer   ", Counter(r.get("error") or r.get("stop") for r in rows if r["selected"] is None))
    seconds = sorted(r["seconds"] for r in rows)
    print(f"seconds      p50 {seconds[len(seconds) // 2]:.2f}  p95 {seconds[int(len(seconds) * 0.95)]:.2f}  max {seconds[-1]:.2f}")
    print("failed calls", sum(r.get("failed", 0) for r in rows), "of", sum(r.get("calls", 1) for r in rows))
    print("tokens       in", sum(r.get("in", 0) for r in rows), "out", sum(r.get("out", 0) for r in rows))


if __name__ == "__main__":
    command, split, name = sys.argv[1:]
    folder = Path(os.environ["MEMORY_SIEVE_DATA"])
    if command == "report":
        report(folder, split, name)
    else:
        run(folder, split, name, {"run": think, "run-fast": fast}[command])
