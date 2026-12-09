"""Run frames through a local vision model (Ollama) and parse the results."""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.request
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from . import prompts
from .frames import Frame
from .rules import RuleSet

VERDICTS = ("good", "warning", "fault", "info")
DEFAULT_MODEL = os.environ.get("RIJCOACH_MODEL", "qwen2.5vl:7b")
OLLAMA_URL = os.environ.get("OLLAMA_HOST", "http://localhost:11434")

# (prompt, list of base64 JPEGs) -> model text
ModelFn = Callable[[str, list[str]], str]


@dataclass
class Event:
    t: float
    theme: str
    verdict: str
    what: str
    rule: str = ""
    advice: str = ""


@dataclass
class Debrief:
    mode: str
    model: str
    events: list[Event] = field(default_factory=list)
    score: int = 0
    note: str = ""
    focus: list[str] = field(default_factory=list)
    plan: list[str] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {v: sum(e.verdict == v for e in self.events) for v in VERDICTS}

    def to_dict(self) -> dict:
        return asdict(self) | {"counts": self.counts()}


def ollama(model: str = DEFAULT_MODEL, url: str = OLLAMA_URL, timeout: int = 600) -> ModelFn:
    """A ModelFn that calls Ollama's /api/generate endpoint."""

    def call(prompt: str, images: list[str]) -> str:
        body = json.dumps({
            "model": model, "prompt": prompt, "images": images, "stream": False,
            "format": "json", "options": {"temperature": 0.1},
        }).encode()
        req = urllib.request.Request(f"{url}/api/generate", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())["response"]

    return call


def extract_json(text: str):
    """Parse JSON from model output, tolerating code fences and surrounding prose."""
    text = re.sub(r"```(?:json)?", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_, close in (("[", "]"), ("{", "}")):
        start, end = text.find(open_), text.rfind(close)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                continue
    return None


def parse_events(raw, rules: RuleSet, valid_times: list[float]) -> list[Event]:
    """Keep well-formed events; snap times to the nearest sampled frame."""
    if isinstance(raw, dict):  # some models wrap the array: {"events": [...]}
        raw = next((v for v in raw.values() if isinstance(v, list)), [])
    if not isinstance(raw, list):
        return []
    events = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            t = float(item.get("t"))
        except (TypeError, ValueError):
            continue
        verdict = str(item.get("verdict", "info")).lower()
        theme = str(item.get("theme", "")).strip()
        if verdict not in VERDICTS or not item.get("what"):
            continue
        if rules.by_id(theme) is None:
            theme = "other"
        if valid_times:
            t = min(valid_times, key=lambda v: abs(v - t))
        events.append(Event(t=t, theme=theme, verdict=verdict, what=str(item["what"]),
                            rule=str(item.get("rule", "")), advice=str(item.get("advice", ""))))
    return events


def _b64(frame: Frame) -> str:
    return base64.b64encode(frame.path.read_bytes()).decode()


def analyse(frames: list[Frame], rules: RuleSet, mode: str, model: ModelFn,
            model_name: str = DEFAULT_MODEL, batch: int = 6,
            progress: Callable[[str], None] = lambda _: None) -> Debrief:
    debrief = Debrief(mode=mode, model=model_name)
    batches = [frames[i:i + batch] for i in range(0, len(frames), batch)]
    for n, part in enumerate(batches, 1):
        progress(f"Analysing part {n} of {len(batches)}")
        times = [f.t for f in part]
        text = model(prompts.examiner(rules, mode, times), [_b64(f) for f in part])
        debrief.events += parse_events(extract_json(text), rules, times)
    debrief.events.sort(key=lambda e: e.t)

    progress("Building the practice plan")
    lines = "\n".join(f"{prompts.fmt_time(e.t)} {e.verdict} {e.theme}: {e.what}"
                      for e in debrief.events)
    summary = extract_json(model(prompts.summary(mode, lines), [])) or {}
    if isinstance(summary, dict):
        try:
            debrief.score = max(0, min(100, round(float(summary.get("score", 0)))))
        except (TypeError, ValueError):
            debrief.score = 0
        debrief.note = str(summary.get("note", ""))
        debrief.focus = [str(x) for x in summary.get("focus", [])][:3]
        debrief.plan = [str(x) for x in summary.get("plan", [])][:5]
    return debrief
