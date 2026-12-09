import json
import shutil
import subprocess

import pytest

from rijcoach import analyzer, frames, prompts, report, rules
from rijcoach.frames import Frame


@pytest.fixture
def ruleset():
    return rules.load("belgium")


def test_rules_load(ruleset):
    assert ruleset.country == "Belgium"
    assert ruleset.by_id("priority_right").title == "Priority to the right"
    assert len(ruleset.themes) >= 10


def test_unknown_country():
    with pytest.raises(FileNotFoundError):
        rules.load("atlantis")


def test_timestamps_spacing_and_cap():
    assert frames.timestamps(20, 5, 48) == [2.5, 7.5, 12.5, 17.5]
    assert len(frames.timestamps(3600, 5, 48)) == 48
    assert frames.timestamps(0, 5, 48) == []


def test_examiner_prompt_lists_times_and_themes(ruleset):
    p = prompts.examiner(ruleset, "me", [2.5, 65.0])
    assert "image 2 = 1:05" in p
    assert "priority_right" in p and "roundabouts" in p
    with pytest.raises(ValueError):
        prompts.examiner(ruleset, "examiner", [1.0])


@pytest.mark.parametrize("text", [
    '[{"t": 1}]',
    '```json\n[{"t": 1}]\n```',
    'Here you go: [{"t": 1}] hope that helps',
])
def test_extract_json_tolerates_wrapping(text):
    assert analyzer.extract_json(text) == [{"t": 1}]


def test_parse_events_filters_and_snaps(ruleset):
    raw = {"events": [
        {"t": 7.1, "theme": "pedestrians", "verdict": "fault", "what": "Did not yield"},
        {"t": "x", "theme": "pedestrians", "verdict": "fault", "what": "bad time"},
        {"t": 2, "theme": "made_up", "verdict": "good", "what": "Unknown theme kept as other"},
        {"t": 2, "theme": "speed_zones", "verdict": "excellent", "what": "bad verdict"},
    ]}
    events = analyzer.parse_events(raw, ruleset, [2.5, 7.5])
    assert [(e.t, e.theme, e.verdict) for e in events] == [
        (7.5, "pedestrians", "fault"), (2.5, "other", "good")]


def test_analyse_with_fake_model(tmp_path, ruleset):
    imgs = []
    for i, t in enumerate([2.5, 7.5]):
        p = tmp_path / f"{i}.jpg"
        p.write_bytes(b"\xff\xd8fake")
        imgs.append(Frame(t=t, path=p))

    def fake(prompt, images):
        if images:
            return json.dumps([{"t": 7.5, "theme": "roundabouts", "verdict": "warning",
                                "what": "Late exit signal", "advice": "Signal right earlier"}])
        return json.dumps({"score": 140, "note": "Getting there", "focus": ["Exits"],
                           "plan": ["Drive 5 roundabouts"]})

    d = analyzer.analyse(imgs, ruleset, "me", fake, model_name="fake")
    assert d.score == 100  # clamped
    assert d.counts()["warning"] == 1

    md, js = report.write(d, ruleset, tmp_path / "out", "drive1")
    text = md.read_text(encoding="utf-8")
    assert "0:07" in text and "Roundabouts" in text and "Signal right earlier" in text
    assert json.loads(js.read_text(encoding="utf-8"))["counts"]["warning"] == 1


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_sample_real_video(tmp_path):
    video = tmp_path / "test.mp4"
    src = "testsrc=duration=12:size=320x240:rate=10"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", src,
                    str(video)], check=True)
    out = frames.sample(video, tmp_path / "frames", every=4, width=160)
    assert [f.t for f in out] == [2.0, 6.0, 10.0]
    assert all(f.path.stat().st_size > 0 for f in out)
