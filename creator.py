"""The creator agent: builds puzzles and improves itself from play data only.

Persistent state (creator_state.json) -- the ONLY thing the creator carries
between rounds, and the only thing it ever updates:
  * topic_weights[topic]  -- how much of the grid each topic gets. This is the
    balancing lever across personas: a persona intent on their expert topic
    needs enough of *their* words in the grid.
  * difficulty[topic]     -- preferred difficulty of that topic's words,
    expressed as target prominence/length when candidates are scored:
    difficulty 0 -> short, headline-prominent entities, friendly clues;
    difficulty 1 -> longer, less prominent entities, fuller-article clues.
  * clue_full_share       -- global share of clues using full-article detail.

After each round, learn() reads ONLY the three play records (which words
each persona solved, gave up, etc.) plus the features the creator itself
assigned when building (topic, prominence, clue detail, crossings). It never
reads any future day's news and has no access to another agent. Updates are
small, bounded, and itemised into a human-readable change list that lands in
the improvement log -- that is what makes the improvement auditable rather
than asserted.
"""
import hashlib
import json
import math
import random
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path

import grid as gridmod
from clues import make_clue
from entities import extract_candidates
from player import PERSONAS, TARGET_SOLVED

TOPICS = ["sports", "entertainment", "current_affairs", "other"]
EXPERT_OF = {v["expert_topic"]: p for p, v in PERSONAS.items()}


def _seeded_rng(*parts):
    h = hashlib.sha256("|".join(str(p) for p in parts).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


@dataclass
class CreatorState:
    topic_weights: dict = field(default_factory=lambda: {
        "sports": 0.32, "entertainment": 0.32, "current_affairs": 0.31, "other": 0.05})
    difficulty: dict = field(default_factory=lambda: {t: 0.45 for t in TOPICS})
    clue_full_share: float = 0.30
    rounds_completed: int = 0

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, d):
        return cls(
            topic_weights={t: float(d["topic_weights"].get(t, 0.05)) for t in TOPICS},
            difficulty={t: float(d["difficulty"].get(t, 0.35)) for t in TOPICS},
            clue_full_share=float(d.get("clue_full_share", 0.35)),
            rounds_completed=int(d.get("rounds_completed", 0)),
        )


class CreatorAgent:
    def __init__(self, state_path):
        self.state_path = Path(state_path)
        if self.state_path.exists():
            self.state = CreatorState.from_dict(
                json.loads(self.state_path.read_text(encoding="utf-8")))
        else:
            self.state = CreatorState()
            self.save()

    def save(self):
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(
            json.dumps(self.state.to_dict(), indent=2), encoding="utf-8")

    # ------------------------------------------------------------- generation
    def _candidate_score(self, cand, rng):
        st = self.state
        difficulty = st.difficulty[cand.topic]
        desired_prom = 0.88 - 0.60 * difficulty
        desired_len = 4.2 + 3.6 * difficulty
        fit = math.exp(-((cand.prominence - desired_prom) ** 2) / 0.035) \
            * math.exp(-((len(cand.answer) - desired_len) ** 2) / 5.0)
        topic_pull = 0.35 + 2.2 * st.topic_weights[cand.topic]
        return topic_pull * (0.25 + fit) + rng.random() * 0.12

    def _topic_quotas(self, want=8, available=None):
        """Topic shares -> word counts by largest-remainder rounding.

        Shares are renormalised over the topics actually present in the
        day's candidate pool, so a quota is never assigned to a topic the
        day's news does not contain.
        """
        topics = available or TOPICS
        total = sum(self.state.topic_weights.get(t, 0) for t in topics) or 1.0
        weights = {t: self.state.topic_weights.get(t, 0) / total for t in topics}
        raw = {t: weights[t] * want for t in topics}
        quota = {t: int(raw[t]) for t in topics}
        for t in sorted(topics, key=lambda t: raw[t] - quota[t], reverse=True):
            if sum(quota.values()) >= want:
                break
            quota[t] += 1
        return quota

    def _quota_order(self, scored, score, want=8, available=None):
        """Order candidates so the topic-weight quotas come first.

        Without this a persona's expert topic could vanish from a grid
        whenever its words cross awkwardly, and the learned weights would
        have no causal effect on the puzzles.
        """
        quota = self._topic_quotas(want, available)
        chosen, rest = [], []
        per_topic = {t: [c for c in scored if c.topic == t] for t in TOPICS}
        for t in TOPICS:
            q = quota.get(t, 0)
            chosen += per_topic[t][:q]
            rest += per_topic[t][q:]
        chosen.sort(key=lambda c: score[c.answer], reverse=True)
        rest.sort(key=lambda c: score[c.answer], reverse=True)
        return chosen + rest

    def generate(self, articles, puzzle_id):
        """Build one puzzle. Returns (puzzle_dict_without_plays, internal)."""
        # The puzzle's news_date is the majority publication date; only
        # articles from that date may supply answers/clues (format rule).
        counts = Counter(a.published_date for a in articles)
        news_date, _ = counts.most_common(1)[0]
        day_articles = [a for a in articles if a.published_date == news_date]
        pool = extract_candidates(day_articles)
        if len(pool) < 8:
            raise RuntimeError(f"Only {len(pool)} candidate answers in {news_date} news")

        rng = _seeded_rng(news_date, puzzle_id, self.state.rounds_completed)
        score = {c.answer: self._candidate_score(c, rng) for c in pool}
        scored = sorted(pool, key=lambda c: score[c.answer], reverse=True)
        available = [t for t in TOPICS if any(c.topic == t for c in pool)]
        ordered = self._quota_order(scored, score, available=available)
        by_answer = {c.answer: c for c in pool}
        # First try to honour the topic quotas exactly, serving the topic
        # furthest behind its quota at each placement (see grid.py); if no
        # quota-exact grid exists in the search budget, fall back to taking
        # the best crossable words regardless of topic.
        quotas = self._topic_quotas(8, available)
        by_topic = {t: [c.answer for c in scored if c.topic == t][:12] for t in TOPICS}
        placements, rows = gridmod.try_build_quotas(by_topic, quotas, rng, restarts=250, scores=score)
        if placements is None:
            placements, rows = gridmod.try_build(
                [c.answer for c in ordered], rng, restarts=400, want=8)
        if placements is None:
            raise RuntimeError(f"Grid search failed for {puzzle_id}: {rows}")
        placements = gridmod.number_words(placements)
        crosses, cross_counts = gridmod.crossings_between(placements)

        words, features = [], []
        for idx, p in enumerate(placements):
            cand = by_answer[p["answer"]]
            diff = self.state.difficulty[cand.topic]
            p_full = min(0.9, max(0.05, 0.08 + 0.65 * diff
                                   + (self.state.clue_full_share - 0.30) * 0.4))
            clue_rng = _seeded_rng(news_date, puzzle_id, p["answer"], "clue")
            detail = "full" if clue_rng.random() < p_full else "headline"
            if detail == "headline" and not cand.headline_sentence:
                detail = "full"
            clue = make_clue(cand, detail)
            words.append({
                "id": p["id"], "direction": p["direction"],
                "row": p["row"] + 1, "col": p["col"] + 1,
                "answer": p["answer"], "clue": clue, "topic": cand.topic,
                "source": {"title": cand.source_title, "url": cand.source_url,
                           "published_date": news_date},
            })
            features.append({
                "id": p["id"], "answer": p["answer"], "topic": cand.topic,
                "prominence": round(cand.prominence, 3), "mentions": cand.mentions,
                "body_mentions": cand.body_mentions, "headline_hits": cand.headline_hits,
                "clue_detail": detail, "crossings": cross_counts[idx],
                "crosses": [],  # filled below, once ids are known
            })
        index_by_pos = {i: placements[i]["id"] for i in range(len(placements))}
        for idx, feat in enumerate(features):
            feat["crosses"] = sorted(index_by_pos[j] for j in crosses[idx])

        distractors = {t: sorted({c.answer for c in pool if c.topic == t}) for t in TOPICS}
        puzzle = {"puzzle_id": puzzle_id, "news_date": news_date, "grid": rows, "words": words}
        internal = {"features": features, "distractors": distractors,
                    "pool_size": len(pool), "state_used": self.state.to_dict()}
        return puzzle, internal

    # ------------------------------------------------------------- learning
    def learn(self, plays, word_features):
        """Update state from play records only. Returns (changes, before, after)."""
        before = self.state.to_dict()
        st = self.state
        changes = []
        feat = {w["id"]: w for w in word_features}
        solved = {}
        attempted = {}
        for play in plays:
            persona = play["persona"]
            solved[persona] = set()
            attempted[persona] = set()
            for att in play["attempts"]:
                # attempts lists exactly the words the persona tried
                # (an empty guess is a tried-and-missed word)
                attempted[persona].add(att["word"])
                # a non-empty guess is either the answer or a wrong word;
                # words_solved already told us the count, and equality with
                # the creator's own answer is how the creator scores attempts
                if att["guess"] and att["guess"] == feat[att["word"]]["answer"]:
                    solved[persona].add(att["word"])

        # 1) Per-persona balance: too few solved -> more of their expert topic
        #    and gentler words there; too many -> fewer, harder expert words.
        for persona, cfg in PERSONAS.items():
            n = len(solved.get(persona, set()))
            err = n - TARGET_SOLVED
            topic = cfg["expert_topic"]
            if abs(err) > 0.5:
                # Persona outcomes adjust ONLY the topic mix here. Difficulty
                # per topic is adjusted once, below, from that topic's own
                # solve rate -- adjusting both from the same signal would
                # double-count it and oscillate.
                factor = math.exp(-0.14 * err)
                old_w = st.topic_weights[topic]
                st.topic_weights[topic] = min(0.50, max(0.08, old_w * factor))
                changes.append(
                    f"{persona} solved {n}/8 (target 5-6): {topic} weight "
                    f"{old_w:.2f}->{st.topic_weights[topic]:.2f}")

        # 2) Per-topic difficulty: topics solved above the target rate by
        #    everyone get harder words next time, and vice versa.
        for topic in TOPICS:
            hits = tries = 0
            for persona in PERSONAS:
                for wid in attempted[persona]:
                    if feat[wid]["topic"] == topic:
                        tries += 1
                        hits += wid in solved[persona]
            if tries >= 4:
                rate = hits / tries
                old_d = st.difficulty[topic]
                # shrink small samples and cap the step: one round is 8 words
                step = 0.55 * (tries / (tries + 4)) * (rate - TARGET_SOLVED / 8)
                step = max(-0.15, min(0.15, step))
                st.difficulty[topic] = min(0.95, max(0.05, old_d + step))
                if abs(st.difficulty[topic] - old_d) > 0.005:
                    changes.append(
                        f"{topic} words solved at {rate:.0%} across personas: "
                        f"difficulty {old_d:.2f}->{st.difficulty[topic]:.2f}")

        # 3) Clue register: if everyone is starving, lean on headline clues
        #    (readable by all); if everyone is glutted, use more full-article
        #    detail (only the expert persona reliably converts it).
        avg = sum(len(s) for s in solved.values()) / max(1, len(solved))
        old_share = st.clue_full_share
        if avg < 5:
            st.clue_full_share = max(0.05, old_share - 0.08)
        elif avg > 6:
            st.clue_full_share = min(0.85, old_share + 0.08)
        if st.clue_full_share != old_share:
            changes.append(
                f"average solved {avg:.1f}/8: full-article clue share "
                f"{old_share:.2f}->{st.clue_full_share:.2f}")

        # renormalise topic weights to sum 1 (clipping may have shifted it)
        total = sum(st.topic_weights.values())
        st.topic_weights = {t: round(w / total, 4) for t, w in st.topic_weights.items()}
        st.rounds_completed += 1
        self.save()
        if not changes:
            changes.append("all personas within target band; state carried over with "
                           "only the renormalisation/round counter applied")
        return changes, before, st.to_dict()
