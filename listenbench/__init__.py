"""ListenBench: a human-judged benchmark for music written in code."""

from listenbench.catalog import get_task, list_tasks, render_prompt
from listenbench.rubric import DIMENSIONS, RUBRIC_VERSION

__all__ = [
    "DIMENSIONS",
    "RUBRIC_VERSION",
    "get_task",
    "list_tasks",
    "render_prompt",
]

__version__ = "0.1.0"
