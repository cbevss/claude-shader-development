import json
from pathlib import Path

import pytest

pytest.importorskip("moderngl")
pytest.importorskip("numpy")
import glsl_harness as harness  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module", autouse=True)
def context_available():
    try:
        harness.create_context().release()
    except harness.NoContext as problem:
        pytest.skip(f"no OpenGL context: {problem}")


def run(capsys, *args):
    code = harness.main([str(a) for a in args] + ["--json"])
    return code, json.loads(capsys.readouterr().out)


def test_error_is_reported_at_the_included_line(tmp_path, capsys):
    (tmp_path / "lib.glsl").write_text("// helper\nfloat f() { return missing_name; }\n", encoding="utf-8")
    (tmp_path / "a.frag").write_text(
        '#include "lib.glsl"\nout vec4 c;\nvoid main() { c = vec4(f()); }\n', encoding="utf-8")
    code, report = run(capsys, "check", tmp_path / "a.frag")
    assert code == 1
    first = report["diagnostics"][0]
    assert (first["file"], first["line"]) == ("lib.glsl", 2)


def test_rim_sphere_centre_is_the_base_colour(capsys, tmp_path):
    out = tmp_path / "rim.png"
    code, report = run(capsys, "render", ROOT / "examples/basic/rim_sphere.frag", "--size", "241x241",
                       "--uniforms-file", ROOT / "templates/uniform_spec.json", "--out", out,
                       "--pixel", f"0.5,0.5={11 / 255},{16 / 255},{32 / 255}", "--tolerance", "0.001")
    assert code == 0, report
    assert out.stat().st_size > 0


def test_rim_sphere_matches_the_formula(tmp_path):
    from colour_math import linear_to_srgb, rim

    ctx = harness.create_context()
    lines = harness.assemble(harness.expand(ROOT / "examples/basic/rim_sphere.frag"), "330")
    program = harness.compile_program(ctx, lines)
    uniforms = {"uBase": (0.0, 0.0, 0.0), "uRim": (1.0, 1.0, 1.0), "uPower": 3.0, "uStrength": 1.0}
    pixels, missing = harness.render(ctx, program, (241, 241), uniforms)
    assert missing == []
    # view is 2.4 units wide: column x has p.x = ((x + 0.5) / 241 - 0.5) * 2.4
    for x in (150, 180, 200, 215):
        px = ((x + 0.5) / 241 - 0.5) * 2.4
        expected = linear_to_srgb(rim((1 - px * px) ** 0.5, 3.0))
        assert float(pixels[120, x, 0]) == pytest.approx(expected, abs=0.002)
    ctx.release()


def test_nan_output_fails_unless_allowed(tmp_path, capsys):
    shader = tmp_path / "nan.frag"
    shader.write_text("out vec4 c;\nuniform float z;\nvoid main() { c = vec4(sqrt(z - 1.0)); }\n", encoding="utf-8")
    code, report = run(capsys, "render", shader, "--size", "4x4", "--uniform", "z=0")
    assert code == 3 and report["statistics"]["nan_pixels"] == 16
    code, _ = run(capsys, "render", shader, "--size", "4x4", "--uniform", "z=0", "--allow-nan")
    assert code == 0


def test_misspelt_uniform_is_reported(tmp_path, capsys):
    shader = tmp_path / "a.frag"
    shader.write_text("out vec4 c;\nuniform float uTime;\nvoid main() { c = vec4(uTime); }\n", encoding="utf-8")
    code, report = run(capsys, "render", shader, "--size", "2x2", "--uniform", "utime=1")
    assert code == 0 and report["unused_uniforms"] == ["utime"]


def test_bad_arguments(capsys, tmp_path):
    code, _ = run(capsys, "check", tmp_path / "none.frag")
    assert code == 2
    shader = ROOT / "examples/basic/rim_sphere.frag"
    spec = tmp_path / "spec.json"
    spec.write_text('{"a": 1}', encoding="utf-8")
    for extra in (["--size", "big"], ["--uniform", "uPower=abc"], ["--pixel", "foo=1"], ["--uniforms-file", spec]):
        code, report = run(capsys, "render", shader, "--size", "8x8", *extra)
        assert code == 2 and report["error"], extra


def test_uniform_types_and_pixel_row(tmp_path, capsys):
    shader = tmp_path / "a.frag"
    shader.write_text("in vec2 v_uv; out vec4 c; uniform uint u; uniform int i; uniform bool b;\n"
                      "void main() { c = vec4(v_uv, float(u) + float(i), b ? 1.0 : 0.0); }\n", encoding="utf-8")
    code, report = run(capsys, "render", shader, "--size", "4x4", "--uniform", "u=2", "--uniform", "i=-1",
                       "--uniform", "b=true", "--pixel", "0.5,0.5=0.625,0.625,1,1", "--pixel", "0,0=0.125,0.125,1,1",
                       "--tolerance", "0.00001")
    assert code == 0, report
