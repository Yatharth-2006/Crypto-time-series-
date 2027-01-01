"""Leaderboard built only from human scores."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def leaderboard(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    by_id = {item["id"]: item for item in manifest["submissions"]}
    grouped: dict[str, list[float]] = defaultdict(list)
    tasks_seen: dict[str, set[str]] = defaultdict(set)
    for score in manifest["scores"]:
        submission = by_id.get(score["submission_id"])
        if submission is None:
            continue
        grouped[submission["model"]].append(float(score["mean"]))
        tasks_seen[submission["model"]].add(submission["task_id"])
    rows = []
    for model, means in grouped.items():
        rows.append(
            {
                "model": model,
                "human_mean": round(sum(means) / len(means), 3),
                "ratings": len(means),
                "tasks": len(tasks_seen[model]),
            }
        )
    rows.sort(key=lambda row: (-row["human_mean"], row["model"]))
    return rows


def format_leaderboard(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No human scores yet."
    lines = ["model\thuman_mean\tratings\ttasks"]
    for row in rows:
        lines.append(f"{row['model']}\t{row['human_mean']:.3f}\t{row['ratings']}\t{row['tasks']}")
    return "\n".join(lines)
