"""Headless WebGL and three.js checks. Needs node, `npm install` in examples/ and Google Chrome."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(
    shutil.which("node") is None or not (ROOT / "examples/node_modules/three").is_dir(),
    reason="needs node and `npm install` in examples/ (plus Chrome)")


def node(script, *args):
    return subprocess.run(["node", str(ROOT / "scripts" / script), "--project", str(ROOT / "examples"), *map(str, args)],
                          capture_output=True, text=True, encoding="utf-8", timeout=240)


def test_webgl_error_maps_through_include(tmp_path):
    (tmp_path / "lib.glsl").write_text("// helper\nfloat f() { return missing_name; }\n", encoding="utf-8")
    (tmp_path / "a.frag").write_text(
        '#include "lib.glsl"\nout vec4 c;\nvoid main() { c = vec4(f()); }\n', encoding="utf-8")
    done = node("webgl_check.mjs", "--json", tmp_path / "a.frag")
    assert done.returncode == 1, done.stderr
    first = json.loads(done.stdout)["files"][0]["diagnostics"][0]
    assert (first["file"], first["line"]) == ("lib.glsl", 2)


def test_examples_compile_as_glsl_es():
    done = node("webgl_check.mjs", ROOT / "examples/basic/rim_sphere.frag",
                ROOT / "examples/intermediate/gradient_scroll.frag", ROOT / "examples/intermediate/debug_faults.frag")
    assert done.returncode == 0, done.stderr


def test_mismatched_varying_fails_to_link(tmp_path):
    (tmp_path / "a.vert").write_text("in vec3 p;\nout vec2 v;\nvoid main() { v = p.xy; gl_Position = vec4(p, 1.0); }\n", encoding="utf-8")
    fragment = tmp_path / "a.frag"
    for kind, expected in (("vec3", 1), ("vec2", 0)):
        fragment.write_text(f"in {kind} v;\nout vec4 c;\nvoid main() {{ c = vec4(v.xy, 0.0, 1.0); }}\n", encoding="utf-8")
        assert node("webgl_check.mjs", tmp_path / "a.vert", fragment).returncode == expected


def scene(tmp_path, name, *args):
    done = node("render_three.mjs", "--scene", ROOT / name, "--out", tmp_path, "--size", "240x240", *args)
    return done, json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))


def test_shader_material_and_tsl_agree(tmp_path):
    done, data = scene(tmp_path, "examples/intermediate/scene.mjs")
    assert done.returncode == 0, done.stderr
    assert data["report"]["shaderMaterialVersusTsl"]["maxDifference"] <= 2
    assert data["report"]["patchedPrograms"] == ["standard-rim:add", "standard-rim:replace"]


def test_hero_look_parity_on_the_object(tmp_path):
    done, data = scene(tmp_path, "examples/advanced/scene.mjs", "--param", "frames=1")
    assert done.returncode == 0, done.stderr
    assert data["report"]["objectOnly"]["maxDifference"] <= 2


def test_instanced_tiles(tmp_path):
    done, data = scene(tmp_path, "examples/intermediate/instancedTiles.mjs")
    assert done.returncode == 0, done.stderr
    report = data["report"]
    assert report["firstTile"]["got"] == report["firstTile"]["expected"]
    assert report["loopDifference"] == 0
    assert report["shaderMaterialVersusTsl"]["maxDifference"] <= 2
    assert report["coverage"]["positionGeometry"] < 0.1 < 0.6 < report["coverage"]["shaderMaterial"]


def test_displacement_and_every_documented_anchor(tmp_path):
    done, data = scene(tmp_path, "examples/advanced/displacedShadow.mjs")
    assert done.returncode == 0, done.stderr
    report = data["report"]
    assert report["depthMaterialChanges"]["pixelsOver2"] > 0
    assert report["normalRecomputeChanges"]["pixelsOver2"] > 0
    assert len(report["anchorMaxDifference"]) == 7 and min(report["anchorMaxDifference"].values()) > 2


def test_scene_that_never_finishes_times_out(tmp_path):
    (tmp_path / "s").mkdir()
    (tmp_path / "s/hang.mjs").write_text("export default () => new Promise(() => {});\n", encoding="utf-8")
    done = node("render_three.mjs", "--scene", tmp_path / "s/hang.mjs", "--out", tmp_path / "out", "--timeout", "2")
    assert done.returncode == 1 and "did not finish" in done.stderr


def test_shader_material_is_rejected_by_webgpu_renderer(tmp_path):
    done, data = scene(tmp_path, "examples/advanced/shaderMaterialOnWebGPU.mjs")
    assert done.returncode == 1
    assert any("is not compatible" in e for e in data["errors"])
