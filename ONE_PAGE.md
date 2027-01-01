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

Initial → after 5 rounds: topic weights sports .32→.30, entertainment
.32→.28, current-affairs .31→.38; difficulty sports .45→.46, entertainment
.45→.54, current-affairs .45→.42; full-article clue share .30→.14.
In words: it learned current-affairs fans were starved (2 of the early
rounds) so it gave that topic more grid share; entertainment words solved
too easily overall so it raised their difficulty and leaned on
headline-register clues less aggressively than it first planned — the
clue-share rule moved down because average solves sat below target in
rounds 2 and 4. Every change is listed per round in
`outputs/improvement_log.md` with before/after state.

## 4. Did it improve? Honest numbers

Rounds (sports/entertainment/current, target 5–6 each): 5/5/5, 6/5/3,
4/7/4, 5/5/3, 6/3/7. Finals (frozen creator, unseen days): 5/6/7, 5/4/6,
4/7/5 — 5 of 9 persona-puzzles in the 5–6 band, all within 4–7.

Against the right control — the *initial* creator (never updated) run on the
same three unseen final days — mean distance from target is **1.28 words
(baseline) vs 0.94 words (learned)**, in-band 4/9 vs 5/9. So the improvement
is real but modest, and within the loop the per-round deviation does **not**
shrink monotonically (0.5, 1.2, 1.5, 1.2, 1.5): each round is a different
day's news with a different candidate pool, and 8 words is a small sample.
Day-pool variance dominates five rounds of adaptation; we report the
baseline comparison rather than cherry-picking a trend line.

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
For real finals, run `--mode final` live (BBC today/yesterday; Guardian key
or daily collection for the third day — see README). All eight delivered
puzzles pass `python check_puzzle.py <file>`.
