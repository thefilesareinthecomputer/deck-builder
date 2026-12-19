"""The release rehearsal must work without Office and the probe must reject a bad export."""
import os
import runpy
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def test_powerpoint_examples_are_self_contained(tmp_path):
    prepare = runpy.run_path(str(SCRIPTS / "powerpoint_examples.py"))["prepare"]
    out = prepare(tmp_path)
    names = {p.stem for p in out.glob("*.pptx")}
    assert {"how-it-works", "minimal", "standard", "full", "designed-dark"} <= names
    assert len([name for name in names if name.startswith("bulk-")]) == 3


@pytest.mark.parametrize(("pages", "status"), [(0, 1), (2, 1), (3, 0)])
def test_powerpoint_probe_checks_pdf(tmp_path, pages, status):
    # Run the shell logic with a temporary fake app and tools. Never launch Office in CI.
    script = (SCRIPTS / "probe_powerpoint.sh").read_text().replace(
        'APP="/Applications/Microsoft PowerPoint.app"', 'APP="$HOME"')
    for name, body in {
        "osascript": 'if [ "$1" = -e ]; then echo false; exit; fi\n'
                     'if [ "$PAGES" != 0 ]; then echo pdf > "$3"; fi\necho slides=3',
        "pdfinfo": 'echo "Pages: $PAGES"',
        "pdffonts": 'echo Arial',
    }.items():
        tool = tmp_path / name
        tool.write_text("#!/bin/sh\n" + body + "\n")
        tool.chmod(0o700)
    deck = tmp_path / "example.pptx"
    deck.touch()
    env = dict(os.environ, HOME=str(tmp_path), PATH=f"{tmp_path}:/usr/bin:/bin", PAGES=str(pages))
    probe = tmp_path / "repo" / "scripts" / "probe_powerpoint.sh"
    probe.parent.mkdir(parents=True)
    probe.write_text(script)
    stage = probe.parents[1] / "tasks" / "powerpoint" / "probe"
    env.pop("PROBE_DIR", None)
    if pages:
        stage = tmp_path / "custom stage"
        env["PROBE_DIR"] = str(stage)
    result = subprocess.run(["bash", str(probe), str(deck)], cwd=tmp_path, env=env, capture_output=True, text=True)
    assert len(list(stage.glob("run.*/probe.pptx"))) == 1
    assert result.returncode == status, result.stdout + result.stderr
