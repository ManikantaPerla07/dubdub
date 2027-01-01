"""9x9 grid construction by randomised backtracking search.

Rules enforced while placing (a small strict crossword):
  * every word after the first must cross at least one placed letter, so the
    word graph is connected by construction;
  * a crossing cell must contain the same letter in both words;
  * cells just beyond a word's ends must be empty (words never run together);
  * a non-crossing cell of a new word may not touch a placed letter sideways
    (no accidental extra words / letter runs are created).
The result therefore has exactly the placed words as its letter runs --
which check_puzzle.py verifies independently.
"""
import random

SIZE = 9


DIR_BIT = {"across": 1, "down": 2}


def _can_place(grid, dirgrid, word, direction, row, col):
    """Return crossing count if placement is legal, else -1.

    An occupied cell may only be shared with a word running in the
    perpendicular direction -- collinear overlap (one word stacked on part
    of a same-direction word) is illegal and is not a crossing.
    """
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    pr, pc = dc, dr  # perpendicular step
    bit = DIR_BIT[direction]
    length = len(word)
    end_r, end_c = row + dr * (length - 1), col + dc * (length - 1)
    if not (0 <= end_r < SIZE and 0 <= end_c < SIZE):
        return -1
    # cells beyond both ends must be empty / off-grid
    for r, c in ((row - dr, col - dc), (end_r + dr, end_c + dc)):
        if 0 <= r < SIZE and 0 <= c < SIZE and grid[r][c] is not None:
            return -1
    crossings = 0
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        cell = grid[r][c]
        if cell is not None:
            if cell != ch or dirgrid[r][c] & bit:
                return -1
            crossings += 1
        else:
            for s in (-1, 1):
                nr, nc = r + pr * s, c + pc * s
                if 0 <= nr < SIZE and 0 <= nc < SIZE and grid[nr][nc] is not None:
                    return -1
    return crossings


def _place(grid, dirgrid, word, direction, row, col):
    dr, dc = (0, 1) if direction == "across" else (1, 0)
    for i, ch in enumerate(word):
        r, c = row + dr * i, col + dc * i
        grid[r][c] = ch
        dirgrid[r][c] |= DIR_BIT[direction]


def _all_placements(grid, dirgrid, word, need_crossing):
    out = []
    length = len(word)
    for direction in ("across", "down"):
        max_r = SIZE - (length if direction == "down" else 1)
        max_c = SIZE - (length if direction == "across" else 1)
        for r in range(max_r + 1):
            for c in range(max_c + 1):
                x = _can_place(grid, dirgrid, word, direction, r, c)
                if x >= 0 and (x >= 1 or not need_crossing):
                    out.append((direction, r, c, x))
    return out


def try_build(ordered_answers, rng, restarts=300, want=8):
    """Try to place `want` words from an ordered candidate list.

    Returns (placements, grid_rows) where placements are dicts with
    answer/direction/row/col (0-based), or (None, diagnostics).
    Each restart reshuffles the tail of the order and picks randomly among
    the best few placements, which is what makes hard combinations succeed
    eventually while staying deterministic for a given seed.
    """
    answers = list(ordered_answers)
    for restart in range(restarts):
        grid = [[None] * SIZE for _ in range(SIZE)]
        dirgrid = [[0] * SIZE for _ in range(SIZE)]
        placements = []
        order = list(answers)
        if restart:
            # Perturb the creator's ordering with a noise window that grows
            # per restart: early restarts respect the ranking, later ones
            # explore genuinely different subsets and anchors.
            window = 2.0 + restart / 15.0
            order = [a for _, a in sorted(
                enumerate(order), key=lambda p: p[0] + rng.random() * window)]
        for ans in order:
            if len(placements) >= want:
                break
            cands = _all_placements(grid, dirgrid, ans, need_crossing=bool(placements))
            if not cands:
                continue
            def score(p):
                direction, r, c, x = p
                centre = abs(r + (len(ans) - 1) / 2 - 4) + abs(c + (len(ans) - 1) / 2 - 4)
                same_dir = sum(1 for q in placements if q["direction"] == direction)
                return (x * 10 - centre * 0.6 - same_dir * 0.8 + rng.random() * 2.0)
            cands.sort(key=score, reverse=True)
            top = cands[: 1 + min(restart // 40, 4)]
            direction, r, c, x = rng.choice(top)
            _place(grid, dirgrid, ans, direction, r, c)
            placements.append({"answer": ans, "direction": direction, "row": r, "col": c})
        if len(placements) == want and _connected(placements):
            rows = ["".join(ch if ch else "#" for ch in row) for row in grid]
            return placements, rows
    return None, f"could not place {want} connected words from {len(answers)} candidates"


def _best_placement(grid, dirgrid, placements, ans, rng, top_k=3):
    cands = _all_placements(grid, dirgrid, ans, need_crossing=bool(placements))
    if not cands:
        return None
    def score(p):
        direction, r, c, x = p
        centre = abs(r + (len(ans) - 1) / 2 - 4) + abs(c + (len(ans) - 1) / 2 - 4)
        same_dir = sum(1 for q in placements if q["direction"] == direction)
        return (x * 10 - centre * 0.6 - same_dir * 0.8 + rng.random() * 2.0)
    cands.sort(key=score, reverse=True)
    return rng.choice(cands[:top_k])


def try_build_quotas(candidates_by_topic, quotas, rng, restarts=250, want=8, scores=None):
    """Build a grid honouring exact per-topic word counts, if one exists.

    At each step the topic furthest behind its quota is served first, and
    among that topic's candidates that can cross the growing grid the one
    with the best combined (creator score, placement quality) is placed --
    feasibility never silently overrides the creator's difficulty choices,
    it only chooses among placeable candidates. Restart noise grows over
    restarts so different combinations get explored. Topics that cannot be
    served right now are revisited after other placements add crossings.
    """
    topics = [t for t, q in quotas.items() if q > 0]
    scores = scores or {}
    for restart in range(restarts):
        noise = 0.04 * restart / 10.0  # 0 on restart 0, ~1.0 by restart 250
        grid = [[None] * SIZE for _ in range(SIZE)]
        dirgrid = [[0] * SIZE for _ in range(SIZE)]
        placements, used = [], set()
        remaining = dict(quotas)
        while len(placements) < want:
            due = [t for t in topics if remaining.get(t, 0) > 0]
            if not due:
                break
            due.sort(key=lambda t: (-remaining[t], rng.random()))
            progress = False
            for topic in due:
                best = None  # (total, ans, pick)
                for ans in candidates_by_topic.get(topic, []):
                    if ans in used:
                        continue
                    pick = _best_placement(grid, dirgrid, placements, ans, rng,
                                           top_k=1 + min(restart // 60, 3))
                    if not pick:
                        continue
                    _direction, r, c, crossings = pick
                    centre = abs(r - 4) + abs(c - 4)
                    total = (2.0 * scores.get(ans, 0.5) + 0.6 * crossings
                             - 0.05 * centre + rng.random() * noise)
                    if best is None or total > best[0]:
                        best = (total, ans, pick)
                if best:
                    _total, ans, pick = best
                    direction, r, c, _x = pick
                    _place(grid, dirgrid, ans, direction, r, c)
                    placements.append({"answer": ans, "direction": direction,
                                       "row": r, "col": c})
                    used.add(ans)
                    remaining[topic] -= 1
                    progress = True
                    break
            if not progress:
                break
        if len(placements) == want and _connected(placements):
            rows = ["".join(ch if ch else "#" for ch in row) for row in grid]
            return placements, rows
    return None, "quota combinations could not all be placed"


def _cells(p):
    dr, dc = (0, 1) if p["direction"] == "across" else (1, 0)
    return {(p["row"] + dr * i, p["col"] + dc * i) for i in range(len(p["answer"]))}


def _connected(placements):
    cells = [_cells(p) for p in placements]
    seen, stack = {0}, [0]
    while stack:
        i = stack.pop()
        for j in range(len(placements)):
            if j not in seen and cells[i] & cells[j]:
                seen.add(j)
                stack.append(j)
    return len(seen) == len(placements)


def crossings_between(placements):
    """word index -> set of word indices it crosses, plus crossing cell count."""
    cells = [_cells(p) for p in placements]
    out = {i: set() for i in range(len(placements))}
    counts = {i: 0 for i in range(len(placements))}
    for i in range(len(placements)):
        for j in range(i + 1, len(placements)):
            shared = cells[i] & cells[j]
            if shared:
                out[i].add(j)
                out[j].add(i)
                counts[i] += len(shared)
                counts[j] += len(shared)
    return out, counts


def number_words(placements):
    """Standard crossword numbering, row-major. Returns placements with id."""
    starts = {}
    for idx, p in enumerate(placements):
        dr, dc = (0, 1) if p["direction"] == "across" else (1, 0)
        key = (p["row"], p["col"])
        starts.setdefault(key, []).append(idx)
    numbers = {}
    n = 0
    for r in range(SIZE):
        for c in range(SIZE):
            if (r, c) in starts:
                n += 1
                numbers[(r, c)] = n
    for p in placements:
        suffix = "A" if p["direction"] == "across" else "D"
        p["id"] = f"{numbers[(p['row'], p['col'])]}{suffix}"
    placements.sort(key=lambda p: (int(p["id"][:-1]), p["id"][-1]))
    return placements
