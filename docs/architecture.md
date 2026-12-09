# Architecture

## Design choices

| Choice | Why |
|---|---|
| Everything local (Ollama + ffmpeg) | Free to run, and drive footage with faces and number plates never leaves the machine |
| Rules as data (`data/*.toml`) | Rules can be reviewed and corrected without touching code; other countries are a new file |
| Judge against rules, not against another driver's video | Two drives are never identical, so frame-by-frame comparison gives false alarms. The experienced driver's drive is a study reference, not the yardstick |
| Model behind a plain function (`ModelFn`) | Swap Ollama for another backend, and test everything with a fake model and no GPU |
| JSON output alongside Markdown | Progress tracking and evaluations read the JSON |

## Pipeline

1. **Sample** (`frames.py`): ffprobe reads the length; ffmpeg grabs one frame every `--every` seconds, centred in each interval, capped at `--max-frames`.
2. **Examine** (`analyzer.analyse`): frames go to the model in batches of 6, each with an examiner prompt listing the frame times and the rule themes. The model returns events: time, theme, verdict, what it saw, the rule, advice.
3. **Clean** (`parse_events`): drops malformed events, maps unknown themes to `other`, snaps times to real frame times.
4. **Summarise**: a text-only pass turns the events into a readiness score, up to 3 focus areas and a practice plan.
5. **Report** (`report.py`): Markdown debrief and JSON data.

## Known limits

Still frames can't show speed, indicators, mirror checks or smoothness. The roadmap adds speed from OCR and GPS and object detection to ground the model; mirror and indicator checks would need a second, driver-facing camera.
