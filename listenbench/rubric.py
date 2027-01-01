"""Human scoring rubric. Scores come from people who listen, not from a model."""

from __future__ import annotations

RUBRIC_VERSION = "1.0"

# Each dimension is scored by a human listener on an integer scale of 1 to 5.
# 1 means the part is missing or wrong. 5 means it is accurate, musical, and finished.
DIMENSIONS: dict[str, str] = {
    "hook": "The main hook is present, recognizable, and returns when the form asks for it.",
    "melody": "The lead line follows the requested contour, phrases, and song form.",
    "pitch": "Notes are in the requested key and land on the intended pitches.",
    "rhythm": "Tempo, meter, and groove stay steady and match the requested feel.",
    "dynamics": "Loud and soft change on purpose: accents, swells, and drops are audible.",
    "bass": "The bass line supports the harmony and stays in time with the pulse.",
    "vocal": "The vocal line, or the sung-style guide melody, tracks the requested tune.",
    "style": "The playing technique matches the request, such as fingerstyle, hybrid, or percussive.",
    "melodious": "The result sounds like music a listener would stay with, not a demo tone.",
    "complete": "The code renders a finished piece with the requested parts, beyond a play control.",
}

SCALE = {
    1: "Missing or unusable",
    2: "Present, but mostly wrong",
    3: "Recognizable, with clear mistakes",
    4: "Accurate, with small slips",
    5: "Accurate, musical, and pitch-sure",
}

MIN_SCORE = 1
MAX_SCORE = 5


def validate_scores(scores: dict[str, int], required: list[str]) -> dict[str, int]:
    """Return cleaned scores, or raise ValueError if a human score is missing or out of range."""
    cleaned: dict[str, int] = {}
    missing = [name for name in required if name not in scores]
    if missing:
        raise ValueError("missing human scores: " + ", ".join(missing))
    extra = [name for name in scores if name not in DIMENSIONS]
    if extra:
        raise ValueError("unknown dimensions: " + ", ".join(extra))
    for name, value in scores.items():
        if name not in required:
            continue
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"{name} must be an integer from {MIN_SCORE} to {MAX_SCORE}")
        if value < MIN_SCORE or value > MAX_SCORE:
            raise ValueError(f"{name} must be an integer from {MIN_SCORE} to {MAX_SCORE}")
        cleaned[name] = value
    return cleaned


def mean_score(scores: dict[str, int]) -> float:
    if not scores:
        raise ValueError("no scores to average")
    return round(sum(scores.values()) / len(scores), 3)
