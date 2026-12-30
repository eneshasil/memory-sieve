"""A fake Claude and a made-up case, shared by the tests."""

import anthropic
import httpx2 as httpx

from memory_sieve.data import Candidate, Case


def make_case(count):
    notes = (Candidate(n, f"notes/{n}.md", f"title-{n}-", f"body-{n}-") for n in range(1, count + 1))
    return Case("x", "Did we decide to heat the greenhouse?", tuple(notes))


def fake_claude(monkeypatch, reply):
    """Route the SDK to `reply(request)` instead of the network."""
    real = anthropic.Anthropic
    client = anthropic.DefaultHttpxClient(transport=httpx.MockTransport(reply))
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: real(api_key="fake", http_client=client, **kw))


def answer(text, stop_reason="end_turn"):
    content = [{"type": "text", "text": text}] if text else []
    body = {"id": "m", "type": "message", "role": "assistant", "model": "x", "content": content,
            "stop_reason": stop_reason, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}}
    return lambda request: httpx.Response(200, json=body)
