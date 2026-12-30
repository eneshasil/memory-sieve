from pathlib import Path

from memory_sieve.data import load_cases, load_labels
from memory_sieve.metrics import Score, score

TOY = Path(__file__).parents[1] / "examples" / "toy"
CASES, LABELS = load_cases(TOY, "toy"), load_labels(TOY, "toy")


def test_hand_scored_example():
    # t1: greenhouse + bike, t2: greenhouse, t3: nothing
    picked = {"t1": [1, 3], "t2": [2], "t3": []}
    assert score(CASES, LABELS, picked) == Score(1, 2, 2, 1, 1)


def test_lazy_sieve_is_quiet_but_misses_everything():
    picked = {"t1": [], "t2": [], "t3": []}
    assert score(CASES, LABELS, picked) == Score(0, 2, 0, 0, 1)


def test_related_note_is_neither_a_hit_nor_noise():
    picked = {"t1": [2], "t2": [], "t3": []}
    assert score(CASES, LABELS, picked) == Score(0, 2, 0, 0, 1)
