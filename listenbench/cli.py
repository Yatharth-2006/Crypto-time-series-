"""Command line for ListenBench."""

from __future__ import annotations

import argparse
import json
import secrets
import sys
from pathlib import Path

from listenbench.catalog import get_task, list_tasks, render_prompt
from listenbench.report import format_leaderboard, leaderboard
from listenbench.rubric import DIMENSIONS, SCALE
from listenbench.store import RunStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="listenbench",
        description="Human-judged benchmark for music written in code.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("tasks", help="List benchmark tasks")

    prompt = sub.add_parser("prompt", help="Print the model prompt for one task")
    prompt.add_argument("task_id")

    rubric = sub.add_parser("rubric", help="Print the human scoring rubric")
    rubric.add_argument("--json", action="store_true")

    init = sub.add_parser("init", help="Create a run directory")
    init.add_argument("run_dir")

    submit = sub.add_parser("submit", help="Add a model submission")
    submit.add_argument("run_dir")
    submit.add_argument("--model", required=True)
    submit.add_argument("--task", required=True)
    submit.add_argument("--code", required=True)
    submit.add_argument("--audio", required=True)

    ballot = sub.add_parser("ballot", help="Write blind human score sheets")
    ballot.add_argument("run_dir")

    score = sub.add_parser("score", help="Record one completed human ballot")
    score.add_argument("run_dir")
    score.add_argument("ballot_json")

    report = sub.add_parser("report", help="Print the human-score leaderboard")
    report.add_argument("run_dir")

    args = parser.parse_args(argv)
    try:
        return _dispatch(args)
    except (KeyError, ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _dispatch(args: argparse.Namespace) -> int:
    if args.command == "tasks":
        for task in list_tasks():
            print(f"{task['id']}\t{task['category']}\t{task['style']}\t{task['title']}")
        return 0
    if args.command == "prompt":
        print(render_prompt(args.task_id))
        return 0
    if args.command == "rubric":
        if args.json:
            print(json.dumps({"dimensions": DIMENSIONS, "scale": SCALE}, indent=2))
        else:
            print("Human judges score each dimension from 1 to 5.\n")
            for name, text in DIMENSIONS.items():
                print(f"{name}: {text}")
            print()
            for value, text in SCALE.items():
                print(f"{value}: {text}")
        return 0
    if args.command == "init":
        store = RunStore(args.run_dir)
        store.create(secrets.token_hex(8))
        for task in list_tasks():
            store.write_prompt(task["id"])
        print(f"created {Path(args.run_dir).resolve()}")
        return 0

    store = RunStore(args.run_dir)
    if args.command == "submit":
        get_task(args.task)
        record = store.add_submission(args.model, args.task, args.code, args.audio)
        print(record["id"])
        for note in record["technical_notes"]:
            print(note)
        return 0
    if args.command == "ballot":
        paths = store.export_ballots()
        for path in paths:
            print(path)
        print(f"{len(paths)} ballots. Model names are hidden on the sheets.")
        return 0
    if args.command == "score":
        record = store.add_human_score(args.ballot_json)
        print(f"{record['submission_id']} mean {record['mean']}")
        return 0
    if args.command == "report":
        print(format_leaderboard(leaderboard(store.load())))
        return 0
    raise ValueError(f"unknown command {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
