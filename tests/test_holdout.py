import json
from pathlib import Path
import shutil
import subprocess
import tomllib
import wave

import pytest

from scenarios.import_holdout import import_holdout


LABELS = Path(__file__).parent / "fixtures/holdout-labels.json"


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg required to cut audio")
def test_verified_holdout_export_builds_a_separate_harbor_task(tmp_path):
    with wave.open(str(tmp_path / "counter.wav"), "wb") as f:
        f.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
        f.writeframes(b"\x00\x00" * 48000)
    baseline = tmp_path / "dataset"
    baseline.mkdir()
    marker = baseline / "must-not-change"
    marker.write_text("synthetic")
    output = tmp_path / "dataset-holdout"
    assert import_holdout([LABELS], tmp_path, output) == (1, 2)
    assert marker.read_text() == "synthetic"
    task = output / "recorded-tiny-t1"
    gold = json.loads((task / "tests/gold.json").read_text())
    assert gold == {
        "family": "nil",
        "forbidden": ["coke", "fries"],
        "gold": [{"name": "double smash", "qty": 1, "mods": ["no onions"]}],
    }
    config = tomllib.loads((task / "task.toml").read_text())
    assert config["metadata"]["category"] == "nil"
    assert config["metadata"]["tags"] == ["next_in_line"]
    audio = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(task / "environment/clip.mp3"), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    assert 0.95 < len(audio) / (2 * 24000) < 1.1
    assert (task / "solution/solve.sh").stat().st_mode & 0o111
    with pytest.raises(FileExistsError):
        import_holdout([LABELS], tmp_path, output)
