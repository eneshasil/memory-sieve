import json

import httpx2 as httpx
import pytest
from helpers import answer, fake_claude, make_case

from memory_sieve.fast import TOPIC_QUESTION, decide, select_fast
from memory_sieve.select import TOP_K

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


def replies(topic, relations, seen=None):
    """Answer the topic question and each note's question; None means the call fails."""

    def reply(request):
        body = json.loads(request.content)
        text = body["messages"][0]["content"]
        if body["system"] == TOPIC_QUESTION:
            if seen is not None:
                seen.append(text)
            form = None if topic is None else {"clear": topic}
        else:
            n = next(n for n in relations if f"title-{n}-" in text)
            form = None if relations[n] is None else {"relation": relations[n]}
        if form is None:
            raise httpx.ReadTimeout("too slow", request=request)
        return answer(json.dumps(form))(request)

    return reply


def test_select_fast_matches_each_answer_to_its_note(monkeypatch):
    fake_claude(monkeypatch, replies(True, {1: NO, 2: LOST, 3: MAYBE, 4: NO, 5: YES}))
    assert select_fast(make_case(TOP_K + 1)) == [2, 3, 5]  # note 6 is never asked about


def test_topic_question_does_not_show_the_notes(monkeypatch):
    seen = []
    fake_claude(monkeypatch, replies(False, dict.fromkeys(range(1, 6), YES), seen))
    assert select_fast(make_case(5)) == []
    assert len(seen) == 1 and "title-" not in seen[0] and "body-" not in seen[0]


def test_select_fast_falls_back_when_most_answers_are_lost(monkeypatch):
    fake_claude(monkeypatch, replies(True, {1: YES, 2: LOST, 3: LOST, 4: LOST, 5: NO}))
    assert select_fast(make_case(5)) is None


def test_select_fast_without_candidates(monkeypatch):
    fake_claude(monkeypatch, replies(True, {}))
    assert select_fast(make_case(0)) == []
