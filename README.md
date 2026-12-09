# Rijcoach

**An AI driving coach for learner drivers in Belgium.** Record a drive, and Rijcoach reviews it against the Belgian road code (Wegcode): priority to the right, signs, traffic lights, speed zones, pedestrian crossings, roundabouts. You get a timestamped debrief and a practice plan for your next session.

Everything runs **locally and for free**: a vision model through [Ollama](https://ollama.com) on your own GPU, and ffmpeg for frames. No cloud API, no subscription, and your footage never leaves your machine.

> **Status:** early (v0.1). The pipeline works end to end on a video file; accuracy is still being measured. See the [roadmap](docs/roadmap.md).

---

## Why

Learning to drive in Belgium, the hard parts are rarely steering. They're the split-second rule calls: *does the car on my right have priority here? which exit is this? is this a zone 30?* An instructor catches these in the moment, but lessons are expensive and there's no replay.

Rijcoach gives you a replay with a coach attached:

1. **Study mode:** an experienced driver does a route while a passenger films. Rijcoach marks the good decisions and the rule behind each one, so you learn the route and the rules before you drive it.
2. **Coaching mode:** you drive (with your guide or instructor), the drive is filmed from a fixed dashboard mount, and Rijcoach flags faults, warnings and good moments.
3. **Progress:** readiness scores across drives show whether your weak spots are improving.

It also works on **simulator footage** (e.g. City Car Driving recordings), which is the cheapest way to drill junctions and roundabouts.

## How it works

```mermaid
flowchart LR
    V[(Drive video<br/>dashcam / phone / simulator)] --> F[frames.py<br/>ffmpeg samples a frame every N s]
    F --> P[prompts.py<br/>examiner prompt + Wegcode themes]
    R[(data/belgium.toml<br/>rule catalogue)] --> P
    P --> M[analyzer.py<br/>local vision model via Ollama]
    M --> E[(Timestamped events<br/>good / warning / fault)]
    E --> S[Summary pass<br/>score, focus areas, plan]
    S --> O[report.py<br/>Markdown + JSON debrief]
```

## Quick start

Requirements: Python 3.11+, [ffmpeg](https://ffmpeg.org), [Ollama](https://ollama.com), and ideally an NVIDIA GPU with 8 GB+ VRAM.

```bash
# 1. Pull a local vision model (once)
ollama pull qwen2.5vl:7b

# 2. Install Rijcoach
git clone https://github.com/devrishal-organisation/rijcoach.git
cd rijcoach
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 3. Analyse a drive
rijcoach analyse my_drive.mp4 --mode me --out reports/
```

You'll get `reports/my_drive.md` (readable debrief) and `reports/my_drive.json` (raw events, for progress tracking and evals).

Other useful commands:

```bash
rijcoach analyse friend_drive.mp4 --mode friend   # study someone else's drive
rijcoach analyse drive.mp4 --every 3 --model llava:13b
rijcoach rules                                    # list the rule themes the coach checks
```

## What it can and can't judge (honestly)

| Can see from frames | Can't reliably see (yet) |
|---|---|
| Signs, lights, road markings | Your actual speed |
| Pedestrian crossings, cyclists | Mirror and blind-spot checks |
| Junction layout and other traffic | Indicator use |
| Lane position, roundabout entry | Smoothness of braking and steering |

Rijcoach is a **coach, not an examiner**. Always confirm rules with your instructor or driving school, and with the official [Wegcode](https://wegcode.be).

## Filming safely and legally

- Only a **passenger** or a **fixed dashboard mount** films. Never hold a phone while driving.
- Footage contains other people's faces and number plates. Keep it private, don't upload it publicly, and **never commit videos to this repo** (`.gitignore` blocks common video formats).

## Project layout

```text
src/rijcoach/
  cli.py          command line entry point
  frames.py       ffmpeg frame sampling
  rules.py        loads the rule catalogue
  data/belgium.toml   Belgian road code themes the coach checks
  prompts.py      examiner and summary prompts
  analyzer.py     calls the local vision model, parses its answers
  report.py       Markdown and JSON debriefs
docs/             architecture and roadmap
tests/            unit tests (no GPU or model needed)
```

## Roadmap (short version)

- [x] v0.1: video → frames → local vision model → debrief
- [ ] Evaluation set: hand-labelled clips and a precision/recall score per rule theme
- [ ] Speed from OCR on simulator HUD and phone GPS track
- [ ] Object detection (YOLO) for signs, lights and pedestrians to ground the model
- [ ] Route matching: compare your drive with the experienced driver's drive on the same route
- [ ] Progress dashboard across drives

Full list: [docs/roadmap.md](docs/roadmap.md).

## Contributing

Issues and pull requests are welcome, especially labelled example clips (simulator footage is ideal: no privacy concerns), rule corrections, and support for other countries' road codes through new files in `src/rijcoach/data/`.

## Disclaimer

Rijcoach is an independent learning tool. It is not affiliated with the Belgian federal government, any regional authority, GOCA or any driving school, and its output is not legal advice or an exam assessment.

## License

[MIT](LICENSE)
