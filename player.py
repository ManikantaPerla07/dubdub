"""The player agent: three fixed personas, no memory, never sees answers.

A transparent knowledge-boundary model of the brief's readers, fixed in code
before any delivered run (MODEL_VERSION) and never updated by the loop:

  * Expert topic (the persona reads full articles on it): an entity is
    recalled when its coverage was substantial enough -- prominence in the
    day's news, repeated mentions, a manageable name length. Full-article
    clue detail helps slightly; extra detail in the article is what they
    read anyway.
  * Other topics (headlines only): an entity is recalled only if it was
    prominent enough in the headlines to stick, the clue uses headline-level
    detail, and the name is manageable. A clue built on full-article detail
    is a wall to them, exactly as the brief implies.
  * Crossing letters rescue borderline words: each already-solved crossing
    adds a fixed bonus, so the order of attempts matters (they do the sure
    entries first, then use the letters earned).
  * A tiny seeded jitter (±0.07) stands in for variations in attention; it is
    a pure function of (puzzle, persona, word), so runs are reproducible and
    the persona still carries no state between puzzles. The runner builds a
    fresh PlayerAgent for every puzzle.

What this is NOT: a person. See ONE_PAGE.md. The point of a fixed,
transparent player is that any improvement in solve rates can only come from
the creator changing the puzzles, never from the "player learning to play".
"""
import hashlib

MODEL_VERSION = "persona-knowledge-v3"
TARGET_SOLVED = 5.5  # midpoint of the brief's 5-or-6 target
KNOW_THRESHOLD = 1.0

PERSONAS = {
    "sports_fan": {"expert_topic": "sports", "miss_limit": 3,
                   "reads": "full articles on sports; headlines only otherwise"},
    "entertainment_fan": {"expert_topic": "entertainment", "miss_limit": 4,
                          "reads": "full articles on entertainment; headlines only otherwise"},
    "current_affairs_fan": {"expert_topic": "current_affairs", "miss_limit": 6,
                            "reads": "full articles on politics/business/tech; headlines only otherwise"},
}


def _uniform(*parts):
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return int.from_bytes(h[:8], "big") / 2**64


class PlayerAgent:
    """Stateless per puzzle: instantiate fresh, call play() once."""

    def _knowledge_score(self, persona, word_feat, solved_ids):
        cfg = PERSONAS[persona]
        expert = word_feat["topic"] == cfg["expert_topic"]
        prom = word_feat["prominence"]
        mentions = min(word_feat["mentions"], 6)
        len_pen = 0.05 * (len(word_feat["answer"]) - 5)
        crossed_solved = len(set(word_feat["crosses"]) & set(solved_ids))
        if expert:
            # Reads the full article: being covered in the body of an article
            # they read is the main signal; headline prominence is secondary,
            # and a full-detail clue costs them nothing.
            # A full-article reader sees the headline too, so headline
            # coverage counts as article coverage for the expert.
            in_body = 1.0 if (word_feat.get("body_mentions", 0) >= 1
                              or word_feat.get("headline_hits", 0) >= 1) else 0.0
            score = (0.55 + 0.30 * in_body + 0.40 * prom + 0.05 * mentions - len_pen
                     + (0.05 if word_feat["clue_detail"] == "full" else 0.0)
                     + 0.20 * crossed_solved)
        else:
            score = (0.10 + 1.15 * prom + 0.05 * mentions - len_pen
                     - (0.45 if word_feat["clue_detail"] == "full" else 0.0)
                     + 0.20 * crossed_solved)
            if word_feat["topic"] == "other":
                score -= 0.15  # nobody reads 'other' in depth
        return score

    def _wrong_guess(self, puzzle_id, persona, word_feat, distractors):
        pool = [d for d in distractors.get(word_feat["topic"], []) if d != word_feat["answer"]]
        same_len = [d for d in pool if len(d) == len(word_feat["answer"])]
        choice_pool = same_len or pool
        if not choice_pool:
            return ""
        if _uniform(MODEL_VERSION, puzzle_id, persona, word_feat["id"], "blank") < 0.3:
            return ""
        idx = int(_uniform(MODEL_VERSION, puzzle_id, persona, word_feat["id"], "wrong") * len(choice_pool))
        return choice_pool[min(idx, len(choice_pool) - 1)]

    def play(self, persona, puzzle_id, news_date, word_features, distractors):
        cfg = PERSONAS[persona]
        remaining = {w["id"]: w for w in word_features}
        solved_ids = []
        attempts = []
        streak = 0
        gave_up = False
        while remaining:
            ranked = sorted(
                remaining.values(),
                key=lambda w: (-self._knowledge_score(persona, w, solved_ids), w["id"]))
            word = ranked[0]
            score = self._knowledge_score(persona, word, solved_ids)
            jitter = (_uniform(MODEL_VERSION, news_date, puzzle_id, persona, word["id"]) - 0.5) * 0.14
            if score + jitter >= KNOW_THRESHOLD:
                guess = word["answer"]
                streak = 0
                solved_ids.append(word["id"])
            else:
                guess = self._wrong_guess(puzzle_id, persona, word, distractors)
                streak += 1
            attempts.append({"word": word["id"], "guess": guess})
            del remaining[word["id"]]
            if streak >= cfg["miss_limit"]:
                gave_up = True
                break
        # Attempts end where play ends: like the sample puzzle, a persona who
        # gives up simply stops (the official checker rejects any further
        # attempts, even empty ones).
        answer_by_id = {w["id"]: w["answer"] for w in word_features}
        return {
            "persona": persona,
            "attempts": attempts,
            "gave_up": gave_up,
            "words_solved": sum(1 for a in attempts if a["guess"] and answer_by_id[a["word"]] == a["guess"]),
        }
