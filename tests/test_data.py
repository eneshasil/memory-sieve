from pathlib import Path

from memory_sieve.data import load_cases, load_labels

TOY = Path(__file__).parents[1] / "examples" / "toy"


def test_cases_keep_search_order_and_top_k():
    case = load_cases(TOY, "toy")[0]
    assert [c.n for c in case.candidates] == [1, 2, 3]
    assert [c.source for c in case.top(1)] == ["notes/greenhouse.md"]


def test_every_case_has_a_consistent_label():
    labels = load_labels(TOY, "toy")
    for case in load_cases(TOY, "toy"):
        label = labels[case.id]
        assert label.none == (not label.must and not label.ok)
        assert label.must <= {c.source for c in case.candidates}
