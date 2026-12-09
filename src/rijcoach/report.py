"""Write debriefs as Markdown (to read) and JSON (for progress tracking and evals)."""

from __future__ import annotations

import json
from pathlib import Path

from .analyzer import Debrief
from .prompts import fmt_time
from .rules import RuleSet

ICONS = {"good": "✅ Good", "warning": "⚠️ Warning", "fault": "❌ Fault", "info": "ℹ️ Note"}


def markdown(d: Debrief, rules: RuleSet, title: str) -> str:
    c = d.counts()
    head = "Study debrief: experienced driver" if d.mode == "friend" else "Your debrief"
    out = [
        f"# {head}: {title}", "",
        f"**Exam readiness:** {d.score}/100. {d.note}".rstrip(), "",
        f"Good: {c['good']} · Warnings: {c['warning']} · Faults: {c['fault']}", "",
    ]
    if d.focus:
        out += ["## Work on next", *[f"- {x}" for x in d.focus], ""]
    if d.plan:
        out += ["## Practice plan", *[f"- {x}" for x in d.plan], ""]
    out += ["## Moments", ""]
    if not d.events:
        out.append("No clear moments found. Try a longer drive with junctions and crossings.")
    for e in d.events:
        theme = rules.by_id(e.theme)
        out.append(f"### {fmt_time(e.t)} · {ICONS.get(e.verdict, e.verdict)} · "
                   f"{theme.title if theme else e.theme}")
        out.append(e.what)
        if e.rule:
            out.append(f"\n*Rule:* {e.rule}")
        if e.advice:
            out.append(f"\n*Next time:* {e.advice}")
        out.append("")
    out += ["---",
            (f"Reviewed from still frames by `{d.model}`. Rijcoach is a coach, not an examiner: "
             f"it can't see speed, mirrors or indicators. Check rules at {rules.source}.")]
    return "\n".join(out) + "\n"


def write(d: Debrief, rules: RuleSet, out_dir: Path, stem: str) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md, js = out_dir / f"{stem}.md", out_dir / f"{stem}.json"
    md.write_text(markdown(d, rules, stem), encoding="utf-8")
    js.write_text(json.dumps(d.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return md, js
