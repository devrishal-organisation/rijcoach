"""Prompts for the examiner pass (per batch of frames) and the summary pass."""

from __future__ import annotations

from .rules import RuleSet

MODES = {
    "friend": (
        "This is an experienced driver. Judge the driving objectively against the road code "
        "(they are not automatically right) so a learner can study the route and the rules."
    ),
    "me": (
        "This is a learner driver preparing for the Belgian practical exam. "
        "Coach them toward passing it."
    ),
}


def fmt_time(t: float) -> str:
    return f"{int(t // 60)}:{int(t % 60):02d}"


def theme_list(rules: RuleSet) -> str:
    return "\n".join(f"- {t.id}: {t.title}. {t.rule} Look for: {t.look_for}" for t in rules.themes)


def examiner(rules: RuleSet, mode: str, times: list[float]) -> str:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {sorted(MODES)}")
    order = ", ".join(f"image {i + 1} = {fmt_time(t)} ({t}s)" for i, t in enumerate(times))
    ids = "|".join(t.id for t in rules.themes)
    return f"""You are a strict but kind {rules.country} driving examiner and trainer. {MODES[mode]}
The images are dashboard-camera frames in time order: {order}.

Check the driving against these road code themes:
{theme_list(rules)}

Only report what is actually visible. Never invent speeds, indicator use or mirror checks you
cannot see; if unsure, say so in "what". Do not quote article numbers.

Return ONLY a JSON array (no markdown, no prose) of up to 6 objects:
{{"t": <seconds as a number, from the list above>,
  "theme": "<one of {ids}>",
  "verdict": "good" | "warning" | "fault" | "info",
  "what": "what is visible or happening, one sentence",
  "rule": "the relevant rule in plain words",
  "advice": "what a good driver does here, one sentence"}}
Return [] if nothing relevant is visible."""


def summary(mode: str, events_text: str) -> str:
    who = "an experienced driver's drive, for a learner to study" if mode == "friend" \
        else "a learner's drive"
    return f"""You are a Belgian driving trainer. Here is a timestamped review of {who}:
{events_text or "No events found."}

Return ONLY JSON (no markdown):
{{"score": <0-100 exam readiness, honest, based only on this evidence>,
  "note": "one short sentence",
  "focus": ["up to 3 specific things to work on"],
  "plan": ["3 concrete practice tasks for the next drive, e.g. route types or junction drills"]}}"""
