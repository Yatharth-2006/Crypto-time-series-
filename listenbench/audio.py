"""Objective WAV checks. These confirm a file can be heard. They do not score musicality."""

from __future__ import annotations

import math
import wave
from pathlib import Path
from typing import Any


def inspect_wav(path: str | Path) -> dict[str, Any]:
    wav_path = Path(path)
    if not wav_path.is_file():
        raise FileNotFoundError(f"audio file not found: {wav_path}")
    with wave.open(str(wav_path), "rb") as handle:
        channels = handle.getnchannels()
        sample_width = handle.getsampwidth()
        sample_rate = handle.getframerate()
        frames = handle.getnframes()
        raw = handle.readframes(frames)
    duration = frames / sample_rate if sample_rate else 0.0
    peak = _peak(raw, sample_width)
    silent = peak < 0.01
    return {
        "path": str(wav_path),
        "channels": channels,
        "sample_width": sample_width,
        "sample_rate": sample_rate,
        "frames": frames,
        "duration_seconds": round(duration, 3),
        "peak": round(peak, 4),
        "silent": silent,
        "audible": (not silent) and duration > 0.5 and sample_rate >= 8000,
    }


def technical_notes(report: dict[str, Any], target_seconds: float) -> list[str]:
    notes: list[str] = []
    if report["silent"]:
        notes.append("WAV is silent or nearly silent.")
    if report["duration_seconds"] < 0.5:
        notes.append("WAV is shorter than half a second.")
    if report["sample_rate"] < 8000:
        notes.append("Sample rate is below 8000 Hz.")
    if target_seconds and report["duration_seconds"] < target_seconds * 0.5:
        notes.append(
            f"WAV is much shorter than the {target_seconds:.0f}s target "
            f"({report['duration_seconds']:.1f}s)."
        )
    if not notes:
        notes.append("WAV opens, has length, and is audible. Musical quality is left to the human judge.")
    return notes


def _peak(raw: bytes, sample_width: int) -> float:
    if not raw or sample_width not in (1, 2, 3, 4):
        return 0.0
    step = sample_width
    peak = 0
    limit = float((1 << (8 * sample_width - 1)) - 1) if sample_width > 1 else 127.0
    # 8-bit WAV is unsigned.
    for index in range(0, len(raw) - step + 1, step):
        chunk = raw[index : index + step]
        if sample_width == 1:
            value = chunk[0] - 128
        else:
            value = int.from_bytes(chunk, "little", signed=True)
        peak = max(peak, abs(value))
    if limit <= 0:
        return 0.0
    return min(1.0, peak / limit)


def write_tone_wav(path: str | Path, seconds: float = 1.0, freq: float = 440.0, rate: int = 22050) -> None:
    """Write a short audible tone. Used by tests and as a render smoke check."""
    wav_path = Path(path)
    n_frames = int(seconds * rate)
    with wave.open(str(wav_path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        frames = bytearray()
        for i in range(n_frames):
            sample = int(16000 * math.sin(2 * math.pi * freq * i / rate))
            frames.extend(sample.to_bytes(2, "little", signed=True))
        handle.writeframes(frames)
