"""Sample still frames from a drive video with ffmpeg."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Frame:
    t: float  # seconds from the start of the video
    path: Path


def _require(tool: str) -> str:
    exe = shutil.which(tool)
    if not exe:
        raise RuntimeError(f"{tool} not found. Install ffmpeg and make sure it is on PATH.")
    return exe


def duration(video: Path) -> float:
    """Video length in seconds."""
    out = subprocess.run(
        [_require("ffprobe"), "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(video)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


def timestamps(length: float, every: float, max_frames: int) -> list[float]:
    """Evenly spaced sample times, centred in each interval, capped at max_frames."""
    if length <= 0 or every <= 0 or max_frames <= 0:
        return []
    step = max(every, length / max_frames)
    times: list[float] = []
    t = step / 2
    while t < length and len(times) < max_frames:
        times.append(round(t, 2))
        t += step
    return times


def sample(video: Path, out_dir: Path, every: float = 5.0, max_frames: int = 48,
           width: int = 960) -> list[Frame]:
    """Extract one JPEG per sample time into out_dir."""
    ffmpeg = _require("ffmpeg")
    out_dir.mkdir(parents=True, exist_ok=True)
    frames: list[Frame] = []
    for i, t in enumerate(timestamps(duration(video), every, max_frames)):
        target = out_dir / f"frame_{i:04d}.jpg"
        subprocess.run(
            [ffmpeg, "-v", "error", "-y", "-ss", f"{t}", "-i", str(video), "-frames:v", "1",
             "-vf", f"scale={width}:-2", "-q:v", "4", str(target)],
            check=True,
        )
        frames.append(Frame(t=t, path=target))
    return frames
