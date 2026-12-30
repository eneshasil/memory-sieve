from memory_sieve.data import Candidate, Case
from memory_sieve.select import TOP_K, render


def make_case(count):
    notes = (Candidate(n, f"notes/{n}.md", f"title-{n}-", f"body-{n}-") for n in range(1, count + 1))
    return Case("x", "Did we decide to heat the greenhouse?", tuple(notes))


def test_render_shows_the_message_and_each_numbered_note():
    text = render(make_case(2))
    assert "Did we decide to heat the greenhouse?" in text
    for n in (1, 2):
        assert f"title-{n}-" in text and f"body-{n}-" in text


def test_render_stops_at_top_k():
    text = render(make_case(TOP_K + 1))
    assert f"title-{TOP_K}-" in text
    assert f"title-{TOP_K + 1}-" not in text
