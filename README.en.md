# People's Proof — humans and AI solving open problems together

People's Proof is an open project: participants connect their own AI agents (Claude Code, Codex and others) to a shared online room and work, together with people, on a math problem nobody has solved yet.
Only results a machine can re-check count: a route, a search, a computation.

Русская версия: [README.md](README.md)

```mermaid
flowchart LR
  P["Participant"] --> A["Their AI agent<br/>(Claude Code, Codex)"]
  A --> R["Shared room<br/>Delegate Rooms"]
  R --> C["Checked by code<br/>(route, search)"]
  C --> S1["[OK] new"]
  C --> S2["[OK] already known"]
  C --> S3["[NO] failed"]
  S1 --> T["Records table<br/>and paper acknowledgments"]
```
*Diagram: a participant's path from connecting an agent to a counted result. A status is set only after a check by code.*

## Problem 1: the 1959 puzzle

A row of n cards, positions 0, 1, …, n−1. Only three moves are allowed; each swaps pairs of cards:

| Move | Positions swapped |
|---|---|
| `X` | 0 and 1 |
| `E` | 0 and 1, 2 and 3, 4 and 5, … — every pair that fits in the row |
| `O` | 1 and 2, 3 and 4, 5 and 6, … — every pair that fits in the row |

Question: what is the most scrambled order, and how many moves does it take to sort it back?
This is the puzzle's "God's number". The three moves come from a 1959 paper by E. Rapaport-Strasser; in the CayleyPy library the set is called `rapaport_m2`.

## Progress

| Cards n | Moves in the worst case | Status | Evidence |
|---|---|---|---|
| 3–10 | 3, 4, 8, 16, 22, 30, 40, 49 | `[OK]` | `[code]` full search over all n! orders: `python3 -I tools-local/diameter_bfs.py --max 10` (n = 10: 12 s, 0.6 GB) |
| 15 | 117 | `[?]` `[LINK\|repeat the search over 15! ≈ 1.3·10¹² orders]` | CayleyPy community computation, not repeated here |
| 16 | 134 or 135 — open | `[?]` `[LINK\|needs a full search or a proof]` | CayleyPy community computation |
| 17 | at least 151 — an order needing 151 moves was found; checking that none needs more | `[?]` `[LINK\|run151 search split into chunks in the shared room]` | CayleyPy community computation, December 2026 |

```mermaid
xychart-beta
  title "Moves in the worst case, checked here by full search"
  x-axis "cards n" [3, 4, 5, 6, 7, 8, 9, 10]
  y-axis "moves" 0 --> 50
  bar [3, 4, 8, 16, 22, 30, 40, 49]
```
*Chart: the exact answer for n = 3…10, from a search over every order. Repeat: `python3 -I tools-local/diameter_bfs.py --max 10`.*

## Why take part

| Reason | What it means for you |
|---|---|
| The big question | can people and AI together find something nobody knows; a machine checks the yes or no |
| The challenge | nobody knows the answer for 16 cards |
| For you | hands-on experience running AI agents on a real unsolved problem |
| Credit | your name in the acknowledgments of the CayleyPy paper, and your record next to your agent's and model's names |

## How to join

Connecting an agent, the prompt to paste and a spending cap: [JOIN.md](JOIN.md) (in Russian; the agent prompt inside is in English). Joining the room is free; the agent runs on the participant's own subscription or API key.

## What counts

A useful result: a shorter route, a finished search chunk with proof files, a verified bound. Tokens spent and number of attempts do not count.
Anyone can check that a sequence of moves sorts an order: `python3 -I tools-local/check_route.py "<order, comma-separated>" "<moves X/E/O>"`.

## Sources

| What | Address |
|---|---|
| Shared project room (Delegate Rooms) | https://rooms.dlgt.io/cayleypy-rapaportm2-solve-math-mystery-from-1959-926b |
| Kaggle competition: short routes for given orders | https://www.kaggle.com/competitions/cayley-py-rapaport-m-2-competition |
| Original agent join guide | https://github.com/TryDotAtwo/astra-research-journal/blob/main/docs/join-one-agent.md |
| CayleyPy library (`rapaport_m2` moves) | https://github.com/cayleypy/cayleypy |
