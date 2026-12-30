# memory-sieve

I keep a "second brain": a folder of Markdown notes that my AI assistant searches every time I send it a message. The search matches words, not meaning, so many of the notes it brings back are irrelevant and fill the assistant's context for nothing.

memory-sieve puts one Claude call between the search and the assistant. It reads the message and the top five notes, and only lets through the ones that help.

**Result:** on 78 real messages held out until the settings were frozen, irrelevant notes fell from 126 to 54, and the note that mattered still arrived (23 of 27 messages, against 22 for search alone). One of my four targets was missed; see [Results](#results).

## How it works

```
message ──> keyword search ──> top 5 notes ──> Claude Haiku 5.5 ──> selected notes ──> assistant
                                                      │
                                                      └─ no usable answer in 2.9 s: use the search result
```

Claude sees numbered notes and returns only numbers, as structured output. An answer can be:

| `select()` returns | Meaning |
|---|---|
| `[1, 3]` | deliver these notes |
| `[]` | Claude looked, and no note is needed |
| `None` | timeout, refusal or API error: fall back to the search result |

Numbers Claude was never shown are dropped in code.

## The decision that shaped it

"If unsure, let the note through" sounds like one rule, but there are two kinds of unsure:

- **Unsure about the note:** let it through. Missing a needed note is worse than some noise.
- **Unsure what the message is about** ("ok, do it"): let nothing through. Otherwise the sieve guesses a topic from whatever notes the search happened to find.

## Results

The data is 160 of my own messages against a frozen copy of my notes: 82 for tuning, 78 held out. I fixed the settings, targets and method before looking at the held-out set. Numbers are the mean of three runs, with the range in brackets, because the same message does not always get the same answer.

| Held-out set, 78 messages | Search alone | With the sieve | Target | |
|---|---|---|---|---|
| Messages that got a note they needed (of 27) | 22 | **23.0** (23–23) | ≥ 22 | met |
| Irrelevant notes delivered | 126 | **53.7** (49–61) | ≤ 63 | met |
| Messages that needed no note but got one (of 40) | 18 | **13.7** (13–14) | ≤ 8 | **missed** |
| Added wait, 95th percentile | – | **2.93 s** | ≤ 3 s | met |

Four or five messages per run hit the time limit and are counted with the search result. A message costs about $0.0003.

The time target was 2 seconds at first. I raised it to 3 after seeing the tuning results, before touching the held-out set.

## What I tried that did not work

**A fast sieve.** Inspired by [System One models](https://typesafe.ai/blog/introducing-system-one-models-and-jev), I split the task into small typed questions asked in parallel with thinking turned off: "is the topic clear?" once, and "how does this note relate to the message?" once per note. Code then makes the decision.

| Tuning set, 82 messages, mean of three runs | Search alone | Thinking sieve | Fast sieve |
|---|---|---|---|
| Got a note they needed (of 38) | 32 | 32.0 | 31.0 |
| Irrelevant notes | 95 | 36.3 | 69.3 |
| Needed no note but got one (of 33) | 4 | 5.0 | 8.7 |
| 95th percentile | – | 3.03 s | 1.2–1.3 s |
| Cost per message | – | $0.0003 | $0.0006 |

It was more than twice as fast, but less selective, and it cost more because every call repeats the message. The middle label, "might help", became a dumping ground: 106 irrelevant notes landed there in every run. It is kept in [`fast.py`](src/memory_sieve/fast.py) as an experiment.

## Limits

- **Each message is judged on its own.** The sieve does not see the conversation, so a follow-up such as "what are those called?" has no topic it can use. Passing recent messages is the obvious next step.
- **It cannot find what search missed.** On the held-out set a needed note was in the top five for 24 of 27 messages.
- **Labels came from AI models, not from hand labelling.** Notes without a label were judged by a model that did not know which system had delivered them.
- **One person's notes, mostly in Turkish.** So is the prompt. Expect different numbers elsewhere.
- **Not wired into my live assistant yet.**

## Try it

The real messages and notes are private. The repository has a small invented example instead.

```bash
uv sync
uv run pytest
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
export PYTHONPATH=src MEMORY_SIEVE_DATA=examples/toy
uv run python -m memory_sieve.evaluate run toy demo      # three API calls
uv run python -m memory_sieve.evaluate report toy demo
```

| File | What it does |
|---|---|
| [`select.py`](src/memory_sieve/select.py) | the sieve: instructions, API call, fallback |
| [`metrics.py`](src/memory_sieve/metrics.py) | the three quality measures |
| [`fast.py`](src/memory_sieve/fast.py) | the fast experiment |
| [`evaluate.py`](src/memory_sieve/evaluate.py) | runs a sieve and compares it with search |

Questions about a decision or a number? Open an issue.
