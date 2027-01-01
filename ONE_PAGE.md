# One page — choices, rejects, learning, and honesty about the player

## 1. Key choices (and why)

- **Deterministic agents, stdlib only.** Creator and player are transparent
  rule/search programs, not LLM calls. The submission must rerun identically
  in a reviewer's environment with no key, no budget, and no network — and
  the improvement claim must be auditable from the log, which a sampled LLM
  player would destroy. (An opt-in LLM clue rewrite exists behind
  `OPENAI_API_KEY`, off by default.)
- **Player = fixed knowledge-boundary model** (`player.py`, model
  `persona-knowledge-v3`, frozen before the delivered run). An expert-topic
  word is recalled based on article coverage (body/headline presence,
  prominence, mentions, length); a headline-only word additionally needs
  headline prominence, a headline-level clue, and gets no help from
  full-article clue detail. Solved crossings add a fixed bonus, attempts
  are greedy easiest-first, and the 3/4/6 consecutive-miss limits end play.
  Because the player cannot change, *any* movement in solve counts is caused
  by the creator changing puzzles.
- **Creator state is tiny and persistent** (`creator_state.json`): topic
  weights (→ exact per-topic word quotas in the grid), per-topic difficulty
  (→ target prominence/length when scoring candidates), and a global
  full-article clue share. Learning is three bounded, itemised update rules
  driven only by that round's three play records (see `creator.learn`).
- **Grid by quota-aware search** (`grid.py`): serves the topic furthest
  behind quota first and picks the best-scoring placeable candidate, with
  growing restart noise; strict no-accidental-runs placement. Exact quotas
  matter: without them a persona's expert topic could vanish from a grid
  and the learned weights would have no causal effect.
- **Clues in two registers**: blanked headline sentences vs blanked body
  sentences carrying article-only detail. That distinction is the creator's
  difficulty dial for headline-only personas, mirroring the brief.

## 2. What we rejected

- **LLM player** (GPT-style persona prompts): non-deterministic, costly,
  needs a key, and its "improvement" can't be separated from sampling noise.
  Also an LLM player given the clues would use general world knowledge,
  violating the "headlines/article-only" knowledge limits.
- **LLM creator as default**: same reproducibility problem; the template
  clue writer is weaker prose but fully auditable. Kept as opt-in only.
- **Scraping full article bodies via GDELT URLs**: paywalls/robots/brittleness.
  GDELT is used headline-only; BBC RSS summaries and the keyed Guardian API
  provide body text when available.
- **Per-word memorised adaptation**: the creator learns topic/difficulty
  parameters, never specific answers — each round is different news, so
  memorisation couldn't transfer anyway.

## 3. What the creator learned (delivered offline run)

Initial → after 5 rounds: topic weights sports .32→.29, entertainment
.32→.35, current-affairs .31→.32; difficulty sports .45→.49, entertainment
.45→.44, current-affairs .45→.36; full-article clue share .30→.22 (after
round 2, when average solves dipped below 5) → back to .30 (after round 5,
when the average overshot to 6.7).
In words: current-affairs words proved hardest across all personas, so the
creator lowered that topic's difficulty; sports words solved too easily, so
their difficulty rose; entertainment — the topic whose fan was most often
short-changed — gained grid share. Every change is listed per round in
`outputs/improvement_log.md` with before/after state.

## 4. Did it improve? Honest numbers

Rounds (sports/entertainment/current, target 5–6 each): 5/5/5, 6/5/3,
4/6/6, 6/4/6, 7/6/7 — per-round deviation from target 0.5, 1.2, 0.8, 0.8,
1.2 words: no monotonic trend, because each round is a different day's
news with a different candidate pool and only 8 words per persona.

The fair test is learned-vs-initial creator on the *same* unseen days.
On the three synthetic offline finals there is no detectable difference
(mean deviation 1.39 learned vs 1.28 baseline, 3/9 vs 4/9 in-band — one
word of noise). On the three **real BBC news finals** (2026-12-30 to
2027-01-01, in `outputs/live-finals/`), the learned creator is clearly
closer: **0.83 vs 1.50 words** mean deviation, **7/9 vs 3/9** persona-puzzles
in the 5–6 band (learned: 5/5/5, 4/6/5, 6/5/8). With n=9 per arm these are
suggestive, not proof — we report both comparisons rather than picking the
flattering one. The state demonstrably adapts in the directions the play
data points, and the adaptation generalises where the news is real.

## 5. Where the player is unlike a real person

- Knowledge is a score over coverage features; a real fan reasons from the
  clue, misremembers, guesses phonetically, and uses partial letters
  cross-by-cross (we model crossings only as a lump bonus).
- Attempt order is strictly easiest-first by that score; people chunk,
  fixate, and give up unevenly. Our give-up is an exact consecutive-miss
  counter; a person's is emotional and path-dependent.
- The tiny seeded jitter is attention noise, not comprehension. The
  "wrong guesses" are other same-topic entities from the day's news, not
  plausible confusions derived from the clue.
- Live-news caveat: on real BBC headlines the extractor occasionally picks
  fragments/first names (e.g. a programme-name token) that a human editor
  would reject; demo-corpus puzzles are cleaner. A production version would
  put a human or LLM editor over candidate selection.

## 6. Submission notes

`python run.py --offline` reproduces the delivered log and puzzles exactly.
Real-news finals generated with the frozen learned creator are in
`outputs/live-finals/` (BBC, 2026-12-30…2027-01-01). `check_puzzle.py`
here is the assignment's own checker, kept verbatim — all offline, live,
and sample puzzles pass it. For a submission on 3 Jan, regeneration on
2 Jan (BBC feeds retain several days) puts the day-before-submit in the
final three; see README.
