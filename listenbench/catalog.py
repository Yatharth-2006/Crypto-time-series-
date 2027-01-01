"""Task catalog and the prompt a model must follow."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any

from listenbench.rubric import DIMENSIONS


def _load() -> dict[str, Any]:
    raw = files("listenbench").joinpath("data/tasks.json").read_text(encoding="utf-8")
    payload = json.loads(raw)
    ids = [task["id"] for task in payload["tasks"]]
    if len(ids) != len(set(ids)):
        raise RuntimeError("task ids must be unique")
    for task in payload["tasks"]:
        unknown = [name for name in task["dimensions"] if name not in DIMENSIONS]
        if unknown:
            raise RuntimeError(f"{task['id']} uses unknown dimensions: {unknown}")
    return payload


def catalog() -> dict[str, Any]:
    return _load()


def list_tasks(category: str | None = None) -> list[dict[str, Any]]:
    tasks = catalog()["tasks"]
    if category:
        tasks = [task for task in tasks if task["category"] == category]
    return tasks


def get_task(task_id: str) -> dict[str, Any]:
    for task in catalog()["tasks"]:
        if task["id"] == task_id:
            return task
    known = ", ".join(task["id"] for task in catalog()["tasks"])
    raise KeyError(f"unknown task {task_id}. Known tasks: {known}")


def render_prompt(task_id: str) -> str:
    """Return the exact prompt to give a model. The model must answer with runnable code."""
    task = get_task(task_id)
    hook = " ".join(task["reference_hook"])
    parts = ", ".join(task["parts"])
    dimensions = ", ".join(task["dimensions"])
    return "\n".join(
        [
            "You are writing music as code.",
            f"Task: {task['id']} — {task['title']}",
            f"Category: {task['category']}",
            f"Style: {task['style']}",
            f"Key: {task['key']}",
            f"Meter: {task['meter']}",
            f"Tempo: {task['tempo_bpm']} BPM",
            f"Target length: about {task['duration_seconds']} seconds",
            f"Required parts: {parts}",
            f"Reference hook: {hook}",
            "",
            task["brief"],
            "",
            "Deliver one program that renders a WAV file of the finished piece.",
            "Use only the language standard library, or document any extra install in one line.",
            "Do not return a play button, a speed slider, or a silent placeholder in place of the music.",
            "The hook, melody, rhythm, dynamics, bass, vocal line, and playing style will be scored by a person who listens to the WAV.",
            f"Scored dimensions for this task: {dimensions}.",
            "Write original music for this brief.",
        ]
    )
