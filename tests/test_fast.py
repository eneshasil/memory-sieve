import pytest

from memory_sieve.fast import decide

YES, MAYBE, NO, LOST = "cevaplar", "yarayabilir", "alakasız", None


@pytest.mark.parametrize(
    ("topic_clear", "answers", "expected"),
    [
        (True, [YES, NO, MAYBE, NO, NO], [1, 3]),
        (True, [NO, NO, NO, NO, NO], []),
        (False, [YES, NO, MAYBE, NO, NO], []),  # unclear topic: no note, however good it looks
        (True, [NO, LOST, MAYBE, NO, NO], [2, 3]),  # a lost answer counts as "not sure"
        (True, [NO, LOST, LOST, NO, NO], [2, 3]),
        (True, [YES, LOST, LOST, LOST, NO], None),  # too little left to trust
        (None, [YES, NO, MAYBE, NO, NO], [1, 3]),  # lost topic answer counts as clear
        (None, [LOST, LOST, LOST, LOST, LOST], None),
        (False, [LOST, LOST, LOST, NO, NO], []),  # the topic answer alone settles it
        (True, [], []),
    ],
)
def test_decide(topic_clear, answers, expected):
    assert decide(topic_clear, dict(enumerate(answers, 1))) == expected
