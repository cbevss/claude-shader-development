"""Needs Blender: set BLENDER_RUNNER to a command (POSIX quoting, forward slashes) or put blender on PATH."""
import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = shlex.split(os.environ.get("BLENDER_RUNNER", "")) or (
    [shutil.which("blender"), "-b", "-t", "4"] if shutil.which("blender") else [])
pytestmark = pytest.mark.skipif(not RUNNER, reason="Blender not available (set BLENDER_RUNNER)")


def blender(script, *args):
    command = [*RUNNER, "--python-exit-code", "1", "--python", str(script), "--", *map(str, args)]
    done = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=3600)
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def test_builder_helpers_and_drivers():
    assert "BLENDER_CHECK_OK" in blender(ROOT / "tests/blender_check.py")


def test_node_rim_matches_the_formula(tmp_path):
    out = tmp_path / "parity.json"
    blender(ROOT / "examples/advanced/blender_parity.py", "--out", out)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["max_error_rim"] <= 0.01
    assert data["layer_weight_facing_blend_0_5"] == pytest.approx(data["expected_one_minus_ndotv"], abs=0.01)


def test_probe_reports_mix_identifiers(tmp_path):
    out = tmp_path / "nodes.json"
    blender(ROOT / "scripts/probe_blender_nodes.py", "--node", "ShaderNodeMix", "--out", out)
    inputs = json.loads(out.read_text(encoding="utf-8"))["nodes"]["ShaderNodeMix"]["inputs"]
    assert {"A_Color", "A_Float", "Factor_Float"} <= {s["identifier"] for s in inputs}
