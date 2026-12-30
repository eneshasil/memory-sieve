import json

import httpx2 as httpx
import pytest
from helpers import answer, fake_claude, make_case

from memory_sieve.select import TOP_K, render, select


def test_render_shows_the_message_and_each_numbered_note():
    text = render(make_case(2))
    assert "Did we decide to heat the greenhouse?" in text
    for n in (1, 2):
        assert f"title-{n}-" in text and f"body-{n}-" in text


def test_render_stops_at_top_k():
    text = render(make_case(TOP_K + 1))
    assert f"title-{TOP_K}-" in text
    assert f"title-{TOP_K + 1}-" not in text


@pytest.mark.parametrize(
    ("claude_said", "expected"),
    [
        ([3, 5], [3, 5]),
        ([5, 3, 3], [3, 5]),
        ([], []),  # Claude looked and no note is needed
        ([3, 99], [3]),  # 99 is not a note
        ([99], None),  # nothing usable left
        ([0, TOP_K, TOP_K + 1], [TOP_K]),  # the last one exists but was never shown
    ],
)
def test_select_keeps_only_numbers_claude_was_shown(monkeypatch, claude_said, expected):
    fake_claude(monkeypatch, answer(json.dumps({"selected": claude_said})))
    assert select(make_case(TOP_K + 3)) == expected


def timeout(request):
    raise httpx.ReadTimeout("too slow", request=request)


@pytest.mark.parametrize(
    "reply",
    [
        timeout,
        lambda request: httpx.Response(529, json={"type": "error", "error": {"type": "overloaded_error", "message": ""}}),
        answer("", stop_reason="refusal"),
        answer('{"selected": [3,', stop_reason="max_tokens"),
    ],
    ids=["timeout", "api_error", "refusal", "cut_off"],
)
def test_select_returns_none_without_a_usable_answer(monkeypatch, reply):
    fake_claude(monkeypatch, reply)
    assert select(make_case(3)) is None
