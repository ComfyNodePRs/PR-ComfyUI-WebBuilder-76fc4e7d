# SiteForge (ComfyUI-WebBuilder) by Geekatplay Studio - Vladimir Chopine, https://geekatplay.com
from pathlib import Path

import pytest

from siteforge import cli

EXAMPLES = sorted((Path(__file__).resolve().parents[1] / "examples").iterdir())


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.name)
def test_examples_build_with_their_creative_json(example, tmp_path):
    assert cli.main(["build", str(example / "plan.json"), "--creative", str(example / "creative.json"),
                     "--out", str(tmp_path)]) == 0
    run_dir = next(tmp_path.iterdir())
    assert (run_dir / "creative.json").exists() and (run_dir / "site" / "css" / "creative.css").exists()


def test_failing_creative_json_stops_the_build(tmp_path, capsys):
    bad = tmp_path / "creative.json"
    bad.write_text('{"sections": [{"section": "hero_parallax", "html": "<p>x</p>"}], "css": ""}', encoding="utf-8")
    assert cli.main(["build", str(EXAMPLES[0] / "plan.json"), "--creative", str(bad), "--out", str(tmp_path / "out")]) == 1
    assert "only these sections can be redesigned" in capsys.readouterr().err
