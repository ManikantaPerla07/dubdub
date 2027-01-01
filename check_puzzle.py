"""Validate a puzzle file against the assignment format.

Usage: python check_puzzle.py your_puzzle.json
Exits 0 and prints PASS, or prints every problem found and exits 1.
Standalone (stdlib only, no project imports) so it can be run on its own,
exactly as the brief asks. Rebuilt from the format spec in the brief:

  puzzle_id final-1|final-2|final-3 (round-1..5 also accepted for loop runs)
  news_date YYYY-MM-DD; grid 9x9 of A-Z/#; exactly 8 words, all connected;
  answers A-Z, >=3 letters, matching the grid; row/col 1-based;
  topic in {sports, entertainment, current_affairs, other};
  source.published_date == news_date;
  plays: the three personas, attempts cover every word once, guess "" is a
  miss, gave_up iff the consecutive-miss limit was reached, words_solved
  matches the guesses that equal the answers.
"""
import json
import re
import sys
from collections import deque

TOPICS = {"sports", "entertainment", "current_affairs", "other"}
MISS_LIMITS = {"sports_fan": 3, "entertainment_fan": 4, "current_affairs_fan": 6}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def letter_runs(grid):
    """All maximal horizontal/vertical runs of letters of length >= 2."""
    runs = []
    n = len(grid)
    for r in range(n):
        c = 0
        while c < n:
            if grid[r][c] != "#":
                start = c
                while c < n and grid[r][c] != "#":
                    c += 1
                if c - start >= 2:
                    runs.append(("across", r + 1, start + 1, "".join(grid[r][start:c])))
            else:
                c += 1
    for c in range(n):
        r = 0
        while r < n:
            if grid[r][c] != "#":
                start = r
                while r < n and grid[r][c] != "#":
                    r += 1
                if r - start >= 2:
                    runs.append(("down", start + 1, c + 1, "".join(grid[k][c] for k in range(start, r))))
            else:
                r += 1
    return runs


def check(puzzle):
    errors = []
    pid = puzzle.get("puzzle_id", "")
    if not re.fullmatch(r"(final-[123]|round-[1-5])", str(pid)):
        errors.append(f"puzzle_id must be final-1..3 (got {pid!r})")
    news_date = puzzle.get("news_date", "")
    if not DATE_RE.match(str(news_date)):
        errors.append(f"news_date must be YYYY-MM-DD (got {news_date!r})")

    grid = puzzle.get("grid")
    if not (isinstance(grid, list) and len(grid) == 9 and
            all(isinstance(r, str) and len(r) == 9 for r in grid)):
        errors.append("grid must be 9 rows of 9 characters")
        return errors
    if any(ch not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ#" for row in grid for ch in row):
        errors.append("grid may only contain A-Z and #")

    words = puzzle.get("words", [])
    if len(words) != 8:
        errors.append(f"exactly 8 words required (got {len(words)})")
    answers = {}
    cells_of = {}
    for w in words:
        wid = w.get("id", "?")
        ans = w.get("answer", "")
        if not re.fullmatch(r"[A-Z]{3,}", str(ans)):
            errors.append(f"{wid}: answer must be A-Z, at least 3 letters (got {ans!r})")
            continue
        if wid in answers:
            errors.append(f"{wid}: duplicate word id")
        answers[wid] = ans
        direction, row, col = w.get("direction"), w.get("row"), w.get("col")
        if direction not in ("across", "down"):
            errors.append(f"{wid}: direction must be across/down")
            continue
        if not (isinstance(row, int) and isinstance(col, int) and 1 <= row <= 9 and 1 <= col <= 9):
            errors.append(f"{wid}: row/col must be 1..9")
            continue
        dr, dc = (0, 1) if direction == "across" else (1, 0)
        cells = [(row + dr * i, col + dc * i) for i in range(len(ans))]
        if cells[-1][0] > 9 or cells[-1][1] > 9:
            errors.append(f"{wid}: word runs off the grid")
            continue
        cells_of[wid] = set(cells)
        for (r, c), ch in zip(cells, ans):
            if grid[r - 1][c - 1] != ch:
                errors.append(f"{wid}: grid letter at ({r},{c}) is "
                              f"{grid[r-1][c-1]!r}, answer needs {ch!r}")
        if not str(w.get("clue", "")).strip():
            errors.append(f"{wid}: empty clue")
        if w.get("topic") not in TOPICS:
            errors.append(f"{wid}: topic must be one of {sorted(TOPICS)}")
        src = w.get("source") or {}
        if src.get("published_date") != news_date:
            errors.append(f"{wid}: source.published_date must equal news_date")
        if not src.get("title") or not src.get("url"):
            errors.append(f"{wid}: source needs title and url")

    # every letter cell must belong to a word, and runs == words
    covered_by_grid = {(r + 1, c + 1) for r in range(9) for c in range(9) if grid[r][c] != "#"}
    covered_by_words = set().union(*cells_of.values()) if cells_of else set()
    if covered_by_grid != covered_by_words:
        errors.append("grid letters and word cells do not match exactly")
    runs = letter_runs(grid)
    run_keys = {(d, r, c) for d, r, c, _ in runs}
    word_keys = {(w["direction"], w["row"], w["col"]) for w in words
                 if w.get("direction") in ("across", "down")}
    if run_keys != word_keys:
        errors.append(f"letter runs in grid {sorted(run_keys)} != declared words {sorted(word_keys)}")

    # connectivity of the word graph (words sharing a cell)
    if len(cells_of) == 8:
        seen, queue = set(), deque([next(iter(cells_of))])
        while queue:
            cur = queue.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            for other, cells in cells_of.items():
                if other not in seen and cells & cells_of[cur]:
                    queue.append(other)
        if seen != set(cells_of):
            errors.append("words are not all connected")

    plays = puzzle.get("plays", [])
    personas = [p.get("persona") for p in plays]
    if set(personas) != set(MISS_LIMITS):
        errors.append(f"plays must be exactly {sorted(MISS_LIMITS)} (got {personas})")
    for play in plays:
        persona = play.get("persona")
        attempts = play.get("attempts", [])
        if [a.get("word") for a in attempts] and \
           sorted(a.get("word") for a in attempts) != sorted(answers):
            errors.append(f"{persona}: attempts must cover each word exactly once")
        solved = sum(1 for a in attempts
                     if a.get("guess") and answers.get(a.get("word")) == a.get("guess"))
        if play.get("words_solved") != solved:
            errors.append(f"{persona}: words_solved={play.get('words_solved')} but guesses solve {solved}")
        streak = max_streak = 0
        for a in attempts:
            if a.get("guess") and answers.get(a.get("word")) == a.get("guess"):
                streak = 0
            else:
                streak += 1
                max_streak = max(max_streak, streak)
        limit = MISS_LIMITS.get(persona)
        if limit:
            reached = max_streak >= limit
            # ones after giving up are empty padding, which would inflate the
            # trailing streak: recompute streak only up to the first hitting point
            streak = 0
            hit_at = None
            for i, a in enumerate(attempts):
                if a.get("guess") and answers.get(a.get("word")) == a.get("guess"):
                    streak = 0
                else:
                    streak += 1
                    if streak >= limit:
                        hit_at = i
                        break
            reached = hit_at is not None
            if bool(play.get("gave_up")) != reached:
                errors.append(f"{persona}: gave_up={play.get('gave_up')} inconsistent with "
                              f"miss limit {limit} (reached={reached})")
            if reached and any(a.get("guess") for a in attempts[hit_at + 1:]):
                errors.append(f"{persona}: guesses after giving up must be empty")
    return errors


def main(argv):
    if len(argv) != 2:
        print("usage: python check_puzzle.py your_puzzle.json")
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        puzzle = json.load(fh)
    errors = check(puzzle)
    if errors:
        print(f"FAIL {argv[1]}")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"PASS {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
