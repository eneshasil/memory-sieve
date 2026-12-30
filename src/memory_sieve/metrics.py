"""How good are the selections, judged by the labels?"""

from dataclasses import dataclass

from memory_sieve.data import Case, Label


@dataclass(frozen=True)
class Score:
    must_hit: int  # messages that got a note they needed
    must_total: int  # messages that need a note
    noise: int  # irrelevant notes delivered
    empty_broken: int  # messages that needed no note but got one
    empty_total: int  # messages that need no note


def score(
    cases: list[Case], labels: dict[str, Label], selections: dict[str, list[int]]
) -> Score:
    """selections: message id -> selected candidate numbers, e.g. {"t1": [1, 3], "t3": []}"""
    must_hit = must_total = noise = empty_broken = empty_total = 0

    for case in cases:
        label = labels[case.id]
        numbers = selections[case.id]
        picked = {c.source for c in case.candidates if c.n in numbers}

        if label.must:
            must_total += 1
        if picked & label.must:
            must_hit += 1

        noise += len(picked - (label.must | label.ok))

        if label.none:
            empty_total += 1
            if picked:
                empty_broken += 1

    return Score(must_hit, must_total, noise, empty_broken, empty_total)
