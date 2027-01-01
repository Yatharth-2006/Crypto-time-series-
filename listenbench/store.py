"""On-disk run store for prompts, submissions, ballots, and human scores."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from listenbench.audio import inspect_wav, technical_notes
from listenbench.catalog import get_task, render_prompt
from listenbench.rubric import mean_score, validate_scores


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def blind_id(model: str, task_id: str, salt: str) -> str:
    digest = hashlib.sha256(f"{salt}:{model}:{task_id}".encode("utf-8")).hexdigest()
    return "L" + digest[:10]


class RunStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.manifest_path = self.root / "run.json"

    def create(self, salt: str) -> dict[str, Any]:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "prompts").mkdir(exist_ok=True)
        (self.root / "submissions").mkdir(exist_ok=True)
        (self.root / "ballots").mkdir(exist_ok=True)
        manifest = {
            "benchmark": "listenbench",
            "created_at": utc_now(),
            "judge": "human",
            "salt": salt,
            "submissions": [],
            "scores": [],
        }
        self._write(manifest)
        return manifest

    def load(self) -> dict[str, Any]:
        if not self.manifest_path.is_file():
            raise FileNotFoundError(f"no run at {self.root}. Create one with listenbench init.")
        return json.loads(self.manifest_path.read_text(encoding="utf-8"))

    def write_prompt(self, task_id: str) -> Path:
        self.load()
        path = self.root / "prompts" / f"{task_id}.txt"
        path.write_text(render_prompt(task_id) + "\n", encoding="utf-8")
        return path

    def add_submission(
        self,
        model: str,
        task_id: str,
        code_path: str | Path,
        audio_path: str | Path,
    ) -> dict[str, Any]:
        manifest = self.load()
        task = get_task(task_id)
        code = Path(code_path)
        if not code.is_file():
            raise FileNotFoundError(f"code file not found: {code}")
        audio = inspect_wav(audio_path)
        submission_id = blind_id(model, task_id, manifest["salt"])
        dest_dir = self.root / "submissions" / submission_id
        dest_dir.mkdir(parents=True, exist_ok=True)
        code_dest = dest_dir / code.name
        audio_dest = dest_dir / "render.wav"
        code_dest.write_bytes(code.read_bytes())
        audio_dest.write_bytes(Path(audio_path).read_bytes())
        record = {
            "id": submission_id,
            "model": model,
            "task_id": task_id,
            "code": str(code_dest.relative_to(self.root)),
            "audio": str(audio_dest.relative_to(self.root)),
            "submitted_at": utc_now(),
            "technical": audio,
            "technical_notes": technical_notes(audio, float(task["duration_seconds"])),
        }
        manifest["submissions"] = [
            item for item in manifest["submissions"] if item["id"] != submission_id
        ]
        manifest["submissions"].append(record)
        self._write(manifest)
        return record

    def export_ballots(self) -> list[Path]:
        manifest = self.load()
        written: list[Path] = []
        for item in manifest["submissions"]:
            task = get_task(item["task_id"])
            ballot = {
                "benchmark": "listenbench",
                "judge": "human",
                "submission_id": item["id"],
                "task_id": task["id"],
                "title": task["title"],
                "category": task["category"],
                "style": task["style"],
                "listen_to": item["audio"],
                "instructions": (
                    "Listen to the WAV before scoring. Score each dimension from 1 to 5. "
                    "Do not use a model to assign these scores."
                ),
                "dimensions": {name: None for name in task["dimensions"]},
                "judge_name": "",
                "notes": "",
            }
            path = self.root / "ballots" / f"{item['id']}.json"
            path.write_text(json.dumps(ballot, indent=2) + "\n", encoding="utf-8")
            written.append(path)
        return written

    def add_human_score(self, ballot_path: str | Path) -> dict[str, Any]:
        manifest = self.load()
        ballot = json.loads(Path(ballot_path).read_text(encoding="utf-8"))
        if ballot.get("judge") != "human":
            raise ValueError("ballot judge must be human")
        submission_id = ballot["submission_id"]
        submission = next((item for item in manifest["submissions"] if item["id"] == submission_id), None)
        if submission is None:
            raise KeyError(f"unknown submission {submission_id}")
        task = get_task(submission["task_id"])
        raw_scores = ballot.get("dimensions") or {}
        if any(value is None for value in raw_scores.values()):
            raise ValueError("every dimension needs a human score from 1 to 5")
        scores = validate_scores({key: int(value) for key, value in raw_scores.items()}, task["dimensions"])
        judge_name = str(ballot.get("judge_name") or "").strip()
        if not judge_name:
            raise ValueError("judge_name is required")
        record = {
            "submission_id": submission_id,
            "task_id": task["id"],
            "judge_name": judge_name,
            "scores": scores,
            "mean": mean_score(scores),
            "notes": str(ballot.get("notes") or ""),
            "scored_at": utc_now(),
        }
        manifest["scores"] = [
            item
            for item in manifest["scores"]
            if not (item["submission_id"] == submission_id and item["judge_name"] == judge_name)
        ]
        manifest["scores"].append(record)
        self._write(manifest)
        return record

    def _write(self, manifest: dict[str, Any]) -> None:
        self.manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
