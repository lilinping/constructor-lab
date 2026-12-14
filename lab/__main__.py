"""Small offline CLI: a worked ledger and replay of synthetic receipts."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from .store import Store


def parser():
    cli = argparse.ArgumentParser(description="Review synthetic deliveries offline.")
    sub = cli.add_subparsers(dest="command", required=True)
    sub.add_parser("lesson", help="Review two fictional cuts in an in-memory ledger.")
    replay = sub.add_parser("replay-receipts", help="Check a synthetic event snapshot in dedicated scratch storage.")
    replay.add_argument("--synthetic", action="store_true", required=True)
    replay.add_argument("--scratch", type=Path, required=True)
    replay.add_argument("--request-id", type=int, required=True)
    replay.add_argument("--sha256", required=True)
    return cli


def lesson(inbox):
    from example import MIN_WAIT, evaluate

    with Store() as store:
        task = store.add_task("lesson", "Question and answer", "Give learners time to think",
                              ["playback", "captions", f"wait >= {MIN_WAIT}s"])
        reports = {r.cut: r for r in inbox}
        outcomes = {}
        for cut, score in evaluate(inbox).items():
            run = store.start_run(task)
            if score is None:
                store.finish_run(run, status="unknown")
                outcomes[cut] = "held"
                continue
            report = reports[cut]
            checks = [report.plays_to_end, report.captions_match, score[0] >= MIN_WAIT]
            store.finish_run(run, status="completed", result={"artifact_exists": True})
            verdict = "pass" if all(checks) else "fail"
            store.review(run, verdict=verdict, checks=checks, note=f"Cut {cut}: {score[0]}s",
                         reviewer="fictional-reviewer")
            outcomes[cut] = store.run(run)["review"]["verdict"]
        return {"scope": "synthetic", "receipts": len(inbox), "reviews": outcomes,
                "summary": store.summary()}


def execute(args):
    if args.command == "lesson":
        from example import INBOX
        return lesson(INBOX)
    if not args.synthetic or os.name != "posix":
        raise ValueError("Synthetic replay requires POSIX")
    from .receipt_replay import replay
    return replay(args.scratch, args.request_id, args.sha256, sys.stdin.buffer)


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    try:
        result = execute(args)
    except (ValueError, OSError, sqlite3.Error) as exc:
        cli.exit(2, f"error: {exc}\n")
    except KeyboardInterrupt:
        return 130
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
