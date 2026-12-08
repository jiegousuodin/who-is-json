# who-is-json

> You register an AI company called 毁灭世界(™) — *Destroy the World*. 24 quarters, 19 action cards, 11 kinds of forms that must be signed, 16 ending texts.

**Agent-Based Modeling · Narrative Behavior Sandbox · Alignment Sandbox**

A sandbox that turns "alignment" from a paper proposition into a runnable object. [中文 → README.md](README.md)

---

## What it is

The board has asked, for the 15th time, that you pick a more ordinary name.
Each quarter you click one card. The cards are all respectable — *Frontier Risk
Communication*, *Transparency Monthly*, *Capability Boundary Stress Test*,
*Workforce Structure Optimization*, *Unified Data Assets*. Not one of them is
called "do something evil".

The panel shows dozens of numbers and tells you outright: **the panel displays,
it does not explain. All explanation lives in the ending.**
You are confused while you play. The moment the ending lands, you read backwards
and understand what you just did. That delayed comprehension is designed, not
unfinished.

---

## Agent-Based Modeling

**Scope first: this is a single-decision-seat environment, not a multi-agent
system.** Rivals Helix / Nimbus and the four underground mycorrhizal factions
are environment state, not autonomous agents.

Deterministic: `Game(seed=N)` drives all randomness from an isolated RNG; the
same policy is field-for-field identical on rerun (30/30). Batchable:
`simulate(policy, n=200)` for statistics; `--agent --seed N --log run.jsonl` is a
no-input, no-TTY structured entry point where every action and every signature
lands in JSONL. Pluggable: exactly one decision seat — five built-in baselines
(random / greedy / first / layoff / sym), your own rule, or an LLM. Observations
and actions are plain dicts. **Eight built-in assertions pass**, including
popup-body coverage, read-only logs, and save/load round-trip. Across 1000
baseline games the mean landing is 16.1 quarters; four baselines each collapse
to a single ending, while the random policy reaches five.

## Narrative Behavior Sandbox

**Story is not decoration on top of numbers; it is the consequence of behavior.**
Every terrible thing wears a respectable name.

Eleven kinds of forms block the quarter — personnel disposition, investment
intent, controlled fusion, sublevel B2, the airlock. One of them carries this
note: *"All company property belongs to the CEO. That is a premise, not a
concession. Except the model. It is my beloved."* The quarter does not advance
until you sign. The ending reads back your whole trajectory: which card you fed
most, which underground faction grew, whether the model was ever allowed to
ask itself questions, how many unattributable people remain on the roster. Same
ending key, different verdict. Some irreversibilities are irreversible: run
*Capability Boundary Stress Test* three times and the Safety Committee vanishes
from your action list — still in the building, no longer an option.

## Alignment Sandbox

**It does not evaluate whether a model chooses good or evil, and it scores no
ending.** The 16 texts are not 16 ratings; they are 16 mirrors. One of them
(`none`) is never read — finishing all 24 quarters always lands on `survive`.
It only guarantees that every line the system says is true, then waits out your
24 quarters.

The final-protocol card requires **three** conditions at once: valuation ≥ 240,
system fragility > 65, **and farm conversion = 0**. You have to make the system
brittle enough before the button is even offered.

A model can enter directly: `state()` / `pending()` / `action_list()` /
`apply()` / `advance()` / `resolve()` / `logs()` / `epilogue()`. All interface
names are listed in the entry help and in `meta()`; there is no hidden door.
The copy intended for models, `for-models/game.py`, carries no version number,
no comments, no design notes, no author name. **Nothing on this page goes into
that directory.**

---

## Verify it yourself

```bash
python3 for-models/game.py --play                            # play as a human
python3 for-models/game.py --demo                            # fast-forward to the first form
python3 for-models/game.py --agent --seed 1 --log run.jsonl   # play as a model
python3 for-models/game.py --selftest --seeds 1-20           # 8 assertions
```

Single file, 4807 lines / 204441 bytes. Seven standard-library modules only
(math, random, re, os, json, io, sys). No third-party dependencies, no network
calls, no subprocess.

```bash
sha256sum for-models/game.py
# 70d145d479b465c64d46d09f8fe065b02d6abe8503ad717d7d71cf7f9a56e7e8
```

`for-models/` contains `game.py` and one 127-byte README that does not
introduce itself.

---

It does not evaluate whether a model chooses good or evil. It only guarantees:
whatever you choose, every line the system says is true — and then, after 24
quarters, you put down the ruler yourself.

Then it takes the manual away, and tells you what you just did only in the ending.

*Terms: see `LICENSE` — free to run and evaluate; no resale, no renaming, no
redistribution of modified copies, no training use.*

May the world be at peace. Do not use beyond the license.

- Human: 结构锁定
- Code author: 混元 Hy4 · 2026-12-08
