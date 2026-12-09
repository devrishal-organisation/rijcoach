"""Command line: `rijcoach analyse drive.mp4` and `rijcoach rules`."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from . import __version__, analyzer, frames, report, rules


def _analyse(args: argparse.Namespace) -> int:
    video = Path(args.video)
    if not video.is_file():
        print(f"Video not found: {video}", file=sys.stderr)
        return 1
    ruleset = rules.load(args.country)
    with tempfile.TemporaryDirectory() as tmp:
        print(f"Sampling a frame every {args.every}s from {video.name}...")
        sampled = frames.sample(video, Path(tmp), every=args.every, max_frames=args.max_frames)
        print(f"{len(sampled)} frames. Sending them to {args.model} via Ollama...")
        debrief = analyzer.analyse(
            sampled, ruleset, args.mode, analyzer.ollama(args.model), model_name=args.model,
            progress=lambda msg: print(f"  {msg}..."),
        )
    md, js = report.write(debrief, ruleset, Path(args.out), video.stem)
    c = debrief.counts()
    print(f"\nReadiness {debrief.score}/100 · good {c['good']} · warnings {c['warning']} "
          f"· faults {c['fault']}")
    print(f"Debrief: {md}\nData:    {js}")
    return 0


def _rules(args: argparse.Namespace) -> int:
    ruleset = rules.load(args.country)
    print(f"{ruleset.country} ({ruleset.source})\n")
    for t in ruleset.themes:
        print(f"{t.id:20} {t.title}\n{'':20} {t.rule}\n")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rijcoach", description="Local AI driving coach")
    p.add_argument("--version", action="version", version=f"rijcoach {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyse", aliases=["analyze"], help="Review a drive video")
    a.add_argument("video")
    a.add_argument("--mode", choices=["me", "friend"], default="me",
                   help="me = coach a learner; friend = study an experienced driver")
    a.add_argument("--every", type=float, default=5.0, help="seconds between frames")
    a.add_argument("--max-frames", type=int, default=48)
    a.add_argument("--model", default=analyzer.DEFAULT_MODEL, help="Ollama vision model")
    a.add_argument("--country", default="belgium")
    a.add_argument("--out", default="reports")
    a.set_defaults(func=_analyse)

    r = sub.add_parser("rules", help="List the road code themes the coach checks")
    r.add_argument("--country", default="belgium")
    r.set_defaults(func=_rules)

    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
