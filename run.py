"""One command runs the whole assignment pipeline.

  python run.py                         # 5 learning rounds, then 3 frozen finals
  python run.py --mode loop             # just the 5 learning rounds (resets state)
  python run.py --mode final            # just the 3 finals, using the learned state
  python run.py --offline               # use the bundled dated demo corpus, no network

Loop mode: the creator starts from its initial state, builds a puzzle per
day's news, the three (fresh, memoryless) personas play it, and the creator
updates its persistent state from the play records alone before the next
round. Nothing is edited by hand between rounds.

Final mode: the learned creator is frozen -- no learning between final
puzzles -- and runs on three days it has never seen.

Every puzzle is validated with check_puzzle.py's logic before being written,
and the improvement log (JSON + Markdown) is written by this code.
"""
import argparse
import json
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from check_puzzle import check as check_puzzle_errors  # noqa: E402
from creator import CreatorAgent  # noqa: E402
from news import bundled_dates, fetch_for_date  # noqa: E402
from player import MODEL_VERSION, PERSONAS, PlayerAgent  # noqa: E402


def recent_dates(n):
    today = date.today()
    return [(today - timedelta(days=i)).isoformat() for i in reversed(range(n))]


def play_all(puzzle, internal):
    plays = []
    for persona in PERSONAS:
        player = PlayerAgent()  # fresh: no memory between puzzles
        plays.append(player.play(persona, puzzle["puzzle_id"], puzzle["news_date"],
                                 internal["features"], internal["distractors"]))
    return plays


def run_puzzle(creator, news_date, puzzle_id, offline, out_dir):
    articles, source_label = fetch_for_date(news_date, offline=offline)
    puzzle, internal = creator.generate(articles, puzzle_id)
    puzzle["plays"] = play_all(puzzle, internal)
    errors = check_puzzle_errors(puzzle)
    if errors:
        raise RuntimeError(f"{puzzle_id} failed validation: {errors}")
    path = out_dir / f"{puzzle_id}.json"
    path.write_text(json.dumps(puzzle, indent=1), encoding="utf-8")
    return puzzle, internal, source_label, path


def fmt_table(entry):
    solved = entry["solved_by_persona"]
    return " | ".join(f"{p.split('_')[0]} {solved[p]}" for p in solved)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=["loop", "final", "all"], default="all")
    ap.add_argument("--offline", action="store_true",
                    help="use bundled demo corpus (data/sample_news) instead of live news")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--final-days", type=int, default=3)
    ap.add_argument("--out-dir", default=str(ROOT / "outputs"))
    ap.add_argument("--keep-state", action="store_true",
                    help="loop mode: do not reset the creator state at the start")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    state_path = out_dir / "creator_state.json"

    log = {"player_model": MODEL_VERSION, "offline": args.offline, "rounds": [], "finals": []}
    if args.mode == "final":
        # preserve the loop rounds already recorded in the existing log file
        existing = out_dir / "improvement_log.json"
        if existing.exists():
            try:
                prev = json.loads(existing.read_text(encoding="utf-8"))
                log["rounds"] = prev.get("rounds", [])
            except Exception:
                pass

    # ------------------------------------------------------------ dates
    if args.offline:
        available = bundled_dates()
        if len(available) < args.rounds + args.final_days:
            raise SystemExit(f"need {args.rounds + args.final_days} bundled days, have {available}")
        loop_dates = available[:args.rounds]
        final_dates = available[args.rounds:args.rounds + args.final_days]
    else:
        all_dates = recent_dates(args.rounds + args.final_days)
        loop_dates, final_dates = all_dates[:args.rounds], all_dates[args.rounds:]

    # ------------------------------------------------------------ loop
    if args.mode in ("loop", "all"):
        if state_path.exists() and not args.keep_state:
            state_path.unlink()
        creator = CreatorAgent(state_path)
        print("== Self-improvement loop ==")
        for i, news_date in enumerate(loop_dates, 1):
            t0 = time.time()
            puzzle, internal, source_label, path = run_puzzle(
                creator, news_date, f"round-{i}", args.offline, out_dir)
            plays = puzzle["plays"]
            changes, before, after = creator.learn(plays, internal["features"])
            entry = {
                "round": i, "puzzle_id": puzzle["puzzle_id"],
                "requested_date": news_date, "news_date": puzzle["news_date"],
                "news_source": source_label, "pool_size": internal["pool_size"],
                "solved_by_persona": {p["persona"]: p["words_solved"] for p in plays},
                "gave_up_by_persona": {p["persona"]: p["gave_up"] for p in plays},
                "words_by_topic": _topic_counts(puzzle),
                "changes": changes,
                "state_before": before, "state_after": after,
                "seconds": round(time.time() - t0, 1),
            }
            log["rounds"].append(entry)
            print(f"round {i} ({puzzle['news_date']}, {source_label}): {fmt_table(entry)}")
            for ch in changes:
                print(f"  creator: {ch}")
        (out_dir / "improvement_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
        write_log_md(log, out_dir / "improvement_log.md")

    # ------------------------------------------------------------ finals (frozen)
    if args.mode in ("final", "all"):
        if not state_path.exists() and args.mode == "final":
            raise SystemExit("no learned creator state found; run "
                             "`python run.py --mode loop` first (or --mode all)")
        creator = CreatorAgent(state_path)  # frozen: learn() is never called here
        print("== Final run (creator frozen, unseen days) ==")
        for i, news_date in enumerate(final_dates, 1):
            puzzle, internal, source_label, path = run_puzzle(
                creator, news_date, f"final-{i}", args.offline, out_dir)
            entry = {
                "final": i, "puzzle_id": puzzle["puzzle_id"],
                "requested_date": news_date, "news_date": puzzle["news_date"],
                "news_source": source_label, "pool_size": internal["pool_size"],
                "solved_by_persona": {p["persona"]: p["words_solved"] for p in puzzle["plays"]},
                "gave_up_by_persona": {p["persona"]: p["gave_up"] for p in puzzle["plays"]},
                "words_by_topic": _topic_counts(puzzle),
            }
            log["finals"].append(entry)
            print(f"final-{i} ({puzzle['news_date']}, {source_label}): {fmt_table(entry)}")
            print(f"  -> {path}")
        (out_dir / "improvement_log.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
        write_log_md(log, out_dir / "improvement_log.md")

    print(f"\nDone. Puzzles and improvement log in {out_dir}")
    print("Validate any file with: python check_puzzle.py <file>")


def _topic_counts(puzzle):
    counts = {}
    for w in puzzle["words"]:
        counts[w["topic"]] = counts.get(w["topic"], 0) + 1
    return counts


def write_log_md(log, path):
    lines = ["# Improvement log", "",
             "_Written by run.py. One entry per learning round; the creator's "
             "changes are exactly what its state-update code applied after reading "
             "how the three personas played._", ""]
    lines.append(f"Player model: `{log['player_model']}` (fixed in all rounds). "
                 f"Offline demo corpus: {log['offline']}. Target: each persona solves 5 or 6 of 8.")
    lines.append("")
    lines.append("| Round | Date | Sports fan | Entertainment fan | Current affairs fan | Gave up | Topics |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in log["rounds"]:
        s = r["solved_by_persona"]
        g = ", ".join(p.split("_")[0] for p, v in r["gave_up_by_persona"].items() if v) or "-"
        topics = ", ".join(f"{t}:{n}" for t, n in sorted(r["words_by_topic"].items()))
        lines.append(f"| {r['round']} | {r['news_date']} | {s['sports_fan']} | "
                     f"{s['entertainment_fan']} | {s['current_affairs_fan']} | {g} | {topics} |")
    lines.append("")
    for r in log["rounds"]:
        lines.append(f"## Round {r['round']} ({r['news_date']}, source: {r['news_source']})")
        lines.append("")
        for ch in r["changes"]:
            lines.append(f"- Creator changed: {ch}")
        lines.append(f"- State after: topic_weights={r['state_after']['topic_weights']}, "
                     f"difficulty={r['state_after']['difficulty']}, "
                     f"clue_full_share={r['state_after']['clue_full_share']}")
        lines.append("")
    if log.get("finals"):
        lines.append("## Finals (frozen creator, unseen days; no learning between them)")
        lines.append("")
        lines.append("| Final | Date | Sports fan | Entertainment fan | Current affairs fan | Topics |")
        lines.append("|---|---|---|---|---|---|")
        for f in log["finals"]:
            s = f["solved_by_persona"]
            topics = ", ".join(f"{t}:{n}" for t, n in sorted(f["words_by_topic"].items()))
            lines.append(f"| {f['final']} | {f['news_date']} | {s['sports_fan']} | "
                         f"{s['entertainment_fan']} | {s['current_affairs_fan']} | {topics} |")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
