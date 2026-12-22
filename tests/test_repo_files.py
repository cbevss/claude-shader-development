import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from colour_math import hex_to_linear

ROOT = Path(__file__).resolve().parents[1]
PYTHON_SCRIPTS = ["glsl_harness.py", "colour_math.py", "blender_nodes.py", "probe_blender_nodes.py"]
NODE_SCRIPTS = ["webgl_check.mjs", "render_three.mjs"]


@pytest.mark.parametrize("name", PYTHON_SCRIPTS)
def test_python_help(name):
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / name), "--help"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "usage" in done.stdout.lower()


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("name", NODE_SCRIPTS)
def test_node_help(name):
    done = subprocess.run(["node", str(ROOT / "scripts" / name), "--help"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert "Usage" in done.stdout


def test_presets_match_between_template_and_examples():
    template = json.loads((ROOT / "templates/rim_presets.json").read_text(encoding="utf-8"))["presets"]
    module = (ROOT / "examples/shared/presets.mjs").read_text(encoding="utf-8")
    found = re.findall(r"'([\w-]+)': \{ base: '(#\w+)', rim: '(#\w+)', power: ([\d.]+), strength: ([\d.]+) \}", module)
    assert {n: {"base": b, "rim": r, "power": float(p), "strength": float(s)} for n, b, r, p, s in found} == template


def test_uniform_spec_is_linear_and_in_range():
    spec = json.loads((ROOT / "templates/uniform_spec.json").read_text(encoding="utf-8"))["uniforms"]
    for name in ("uBase", "uRim"):
        assert spec[name]["value"] == pytest.approx(hex_to_linear(spec[name]["note"]), abs=1e-6)
    for name in ("uPower", "uStrength"):
        low, high = spec[name]["range"]
        assert low <= spec[name]["value"] <= high


def test_frontmatter():
    head = (ROOT / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    meta = yaml.safe_load(head)
    assert meta["name"] == "shader-development"
    assert len(meta["description"]) <= 450
    assert len(meta["compatibility"]) < 500
