# Roadmap

Rijcoach is built in small, useful steps. Each milestone should leave something a learner can use.

## v0.1: first debrief (done)

- [x] Sample frames from a video with ffmpeg
- [x] Belgian road code themes as data (`src/rijcoach/data/belgium.toml`)
- [x] Examiner prompt per batch of frames, summary prompt for score, focus areas and plan
- [x] Local vision model through Ollama, robust JSON parsing
- [x] Markdown and JSON debriefs, CLI, unit tests, CI

## v0.2: measure before improving

- [ ] `evals/`: 20–30 short labelled clips (simulator footage first) with expected events
- [ ] `rijcoach eval`: precision and recall per theme, compared across models and prompts
- [ ] Pick the default model from eval results, not guesswork

## v0.3: ground the model in detections

- [ ] YOLO detection for traffic lights, signs, pedestrians and cyclists; pass detections into the prompt
- [ ] OCR of the speedometer on simulator recordings; GPS speed from a phone track for real drives
- [ ] Speed-zone checks using detected signs plus measured speed

## v0.4: compare drives

- [ ] Route matching between an experienced driver's drive and the learner's drive
- [ ] Side-by-side debrief: what the experienced driver did at the same junction
- [ ] Progress history across drives (readiness trend, recurring faults)

## Later

- [ ] Small web UI for upload and review
- [ ] Rule sets for other countries
- [ ] Short clips around each fault, ready to rewatch
