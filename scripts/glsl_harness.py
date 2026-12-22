#!/usr/bin/env python3
"""Compile and render a fragment shader headlessly, with errors mapped to file and line.

The fragment shader declares `in vec2 v_uv;` (0..1, origin bottom left) and one vec4 output.
Omit `#version`: the harness adds `#version 330 core`. `#include "file.glsl"` is expanded
relative to the including file.

    python glsl_harness.py check shader.frag
    python glsl_harness.py render shader.frag --out out.png --size 512x512 --uniform uTime=1.5
    python glsl_harness.py render shader.frag --uniforms-file spec.json --pixel 0.5,0.5=1,0,0,1

Exit codes: 0 ok; 1 compile or link error; 2 bad arguments or source; 3 NaN/Inf or a failed
pixel assertion; 4 no OpenGL context available.

Needs: moderngl, numpy and (for PNG input or output) pillow.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glsl_source import SourceError, assemble, expand, parse_log, text_of  # noqa: E402

VERTEX = """#version 330 core
in vec2 a_position;
out vec2 v_uv;
void main() {
    v_uv = a_position * 0.5 + 0.5;
    gl_Position = vec4(a_position, 0.0, 1.0);
}
"""


class NoContext(RuntimeError):
    pass


class CompileError(RuntimeError):
    def __init__(self, stage: str, diagnostics, log: str):
        super().__init__(log)
        self.stage, self.diagnostics, self.log = stage, diagnostics, log


def _require(name: str, package: str):
    try:
        return __import__(name)
    except ImportError as missing:
        raise SystemExit(f"error: {package} is required: python -m pip install {package}") from missing


def create_context():
    moderngl = _require("moderngl", "moderngl")
    errors = []
    # Default backend first; EGL is the usual route on a Linux machine with no display.
    for extra in ({}, {"backend": "egl"}):
        try:
            return moderngl.create_context(standalone=True, require=330, **extra)
        except Exception as problem:  # moderngl raises plain Exception here
            errors.append(str(problem))
    raise NoContext("no OpenGL 3.3 context: " + "; ".join(errors))


def compile_program(ctx, lines):
    """Compile and link, raising CompileError with mapped diagnostics."""
    try:
        return ctx.program(vertex_shader=VERTEX, fragment_shader=text_of(lines))
    except Exception as problem:
        log = str(problem)
        stage = "link" if "linker" in log.lower() else "compile"
        raise CompileError(stage, parse_log(log, lines), log) from None


def parse_value(text: str):
    parts = [p.strip() for p in text.split(",")]
    values = []
    for part in parts:
        if part in ("true", "false"):
            values.append(part == "true")
        else:
            try:
                values.append(float(part))
            except ValueError:
                raise SourceError(f"expected a number, true or false, got {part!r}") from None
    return values[0] if len(values) == 1 else tuple(values)


def parse_pairs(items, label):
    out = {}
    for item in items or []:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise SourceError(f"{label} must be name=value, got {item!r}")
        out[key] = value
    return out


def load_uniform_file(path: Path) -> dict:
    """Read {"uniforms": {name: {"value": ...}}} (see templates/uniform_spec.json)."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("uniforms"), dict):
        raise SourceError(f'{Path(path).name}: expected {{"uniforms": {{name: {{"value": ...}}}}}}')
    out = {}
    for name, entry in data["uniforms"].items():
        if not isinstance(entry, dict) or "value" not in entry:
            raise SourceError(f'{Path(path).name}: uniform {name} needs a "value"')
        value = entry["value"]
        out[name] = tuple(value) if isinstance(value, list) else value
    return out


def set_uniforms(program, uniforms: dict) -> list[str]:
    """Assign uniforms; return names the linked program does not have (misspelt or optimised away)."""
    missing = []
    for name, value in uniforms.items():
        member = program.get(name, None)
        if member is None:
            missing.append(name)
            continue
        try:
            integer = member.fmt[-1] in "iI"      # signed (also bool and sampler) or unsigned
            if isinstance(value, tuple):
                value = tuple(int(v) if integer else v for v in value)
            elif integer:
                value = int(value)
            member.value = value
        except Exception as problem:
            raise SourceError(f"uniform {name}: cannot assign {value!r} ({problem})") from None
    return missing


def render(ctx, program, size, uniforms=None, textures=None):
    """Draw one fullscreen triangle into an RGBA32F target. Returns (array[h,w,4] top row first, missing)."""
    np = _require("numpy", "numpy")
    width, height = size
    missing = set_uniforms(program, uniforms or {})
    owned = []
    try:
        for unit, (name, path) in enumerate((textures or {}).items()):
            image_module = _require("PIL.Image", "pillow") and sys.modules["PIL.Image"]
            image = image_module.open(path).convert("RGBA").transpose(image_module.Transpose.FLIP_TOP_BOTTOM)
            texture = ctx.texture(image.size, 4, image.tobytes())  # raw texels: no sRGB decode
            owned.append(texture)
            texture.use(unit)
            if set_uniforms(program, {name: unit}):
                missing.append(name)
        triangle = np.array([-1, -1, 3, -1, -1, 3], dtype="f4")
        buffer = ctx.buffer(triangle.tobytes())
        vao = ctx.vertex_array(program, [(buffer, "2f", "a_position")])
        colour = ctx.texture((width, height), 4, dtype="f4")
        target = ctx.framebuffer(color_attachments=[colour])
        owned += [buffer, vao, colour, target]
        target.use()
        target.clear(0.0, 0.0, 0.0, 0.0)
        vao.render()
        pixels = np.frombuffer(target.read(components=4, dtype="f4"), dtype="f4").reshape(height, width, 4)
        return np.flipud(pixels).copy(), missing
    finally:
        for item in reversed(owned):
            item.release()


def statistics(pixels) -> dict:
    np = _require("numpy", "numpy")
    finite = np.isfinite(pixels)
    clean = np.where(finite, pixels, 0.0)
    return {
        "nan_pixels": int(np.isnan(pixels).any(axis=2).sum()),
        "inf_pixels": int(np.isinf(pixels).any(axis=2).sum()),
        "min": [round(float(v), 6) for v in clean.min(axis=(0, 1))],
        "max": [round(float(v), 6) for v in clean.max(axis=(0, 1))],
        "mean": [round(float(v), 6) for v in clean.mean(axis=(0, 1))],
    }


def save_png(pixels, path: Path, encode: str = "none") -> None:
    np = _require("numpy", "numpy")
    _require("PIL.Image", "pillow")
    from PIL import Image

    rgb = np.clip(np.nan_to_num(pixels[..., :3], nan=0.0, posinf=1.0, neginf=0.0), 0.0, 1.0)
    if encode == "srgb":
        rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray((rgb * 255.0 + 0.5).astype("uint8"), "RGB").save(path, optimize=True)


def check_pixels(pixels, assertions, tolerance) -> list[str]:
    height, width = pixels.shape[:2]
    failures = []
    for spec in assertions or []:
        where, sep, expect = spec.partition("=")
        if not sep:
            raise SourceError(f"--pixel must be u,v=r,g,b[,a], got {spec!r}")
        try:
            u, v = (float(x) for x in where.split(","))
            wanted = [float(x) for x in expect.split(",")]
        except ValueError:
            raise SourceError(f"--pixel must be u,v=r,g,b[,a] with numbers, got {spec!r}") from None
        x = min(width - 1, max(0, int(u * width)))
        y = height - 1 - min(height - 1, max(0, int(v * height)))    # v counts up, rows count down
        got = [float(c) for c in pixels[y, x][: len(wanted)]]
        if any(not abs(g - w) <= tolerance for g, w in zip(got, wanted)):
            failures.append(f"pixel at uv {u},{v}: expected {wanted}, got {[round(g, 4) for g in got]}")
    return failures


def parse_size(text: str) -> tuple[int, int]:
    try:
        width, height = (int(x) for x in text.lower().split("x"))
    except ValueError:
        raise SourceError(f"--size must look like 512x512, got {text!r}") from None
    if not (1 <= width <= 8192 and 1 <= height <= 8192):
        raise SourceError("--size must be between 1 and 8192 per side")
    return width, height


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "render"))
    parser.add_argument("shader", type=Path, help="fragment shader file")
    parser.add_argument("--define", action="append", help="NAME=value preprocessor define (repeatable)")
    parser.add_argument("--uniform", action="append", help="name=v or name=x,y,z (repeatable)")
    parser.add_argument("--uniforms-file", type=Path, help="JSON uniform spec; --uniform overrides it")
    parser.add_argument("--texture", action="append", help="samplerName=image.png (repeatable)")
    parser.add_argument("--size", default="512x512")
    parser.add_argument("--out", type=Path, help="write the result as PNG (values clamped to 0..1)")
    parser.add_argument("--encode", choices=("none", "srgb"), default="none",
                        help="srgb if the shader writes linear values")
    parser.add_argument("--pixel", action="append", help="assert u,v=r,g,b[,a] on the raw float output")
    parser.add_argument("--tolerance", type=float, default=0.004)
    parser.add_argument("--allow-nan", action="store_true", help="do not fail on NaN or Inf output")
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    report: dict = {"shader": args.shader.name, "ok": False}

    def finish(code: int, lines=()) -> int:
        report["ok"] = code == 0
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for line in lines:
                print(line, file=sys.stderr if code else sys.stdout)
        return code

    try:
        size = parse_size(args.size)
        lines = assemble(expand(args.shader), "330", parse_pairs(args.define, "--define"))
        uniforms = load_uniform_file(args.uniforms_file) if args.uniforms_file else {}
        uniforms.update({k: parse_value(v) for k, v in parse_pairs(args.uniform, "--uniform").items()})
        textures = parse_pairs(args.texture, "--texture")
        ctx = create_context()
        report["renderer"] = ctx.info["GL_RENDERER"]
        report["gl_version"] = ctx.info["GL_VERSION"]
        program = compile_program(ctx, lines)
        if args.command == "check":
            return finish(0, [f"{args.shader.name}: compiled and linked"])
        pixels, missing = render(ctx, program, size, uniforms, textures)
        report["unused_uniforms"] = missing
        report["statistics"] = stats = statistics(pixels)
        failures = check_pixels(pixels, args.pixel, args.tolerance)
        if not args.allow_nan and (stats["nan_pixels"] or stats["inf_pixels"]):
            failures.append(f"{stats['nan_pixels']} NaN and {stats['inf_pixels']} Inf pixels")
        report["failures"] = failures
        if args.out:
            save_png(pixels, args.out, args.encode)
            report["out"] = args.out.name
        notes = [f"warning: uniform {n} is not used by the linked program" for n in missing]
        if failures:
            return finish(3, notes + [f"error: {f}" for f in failures])
        return finish(0, notes + [f"{args.shader.name}: rendered {size[0]}x{size[1]}, "
                                  f"min {stats['min']}, max {stats['max']}"])
    except CompileError as problem:
        report["stage"] = problem.stage
        report["diagnostics"] = [vars(d) for d in problem.diagnostics]
        report["log"] = problem.log
        shown = [d.format() for d in problem.diagnostics] or [problem.log.strip()]
        return finish(1, [f"{problem.stage} error:"] + shown)
    except NoContext as problem:
        report["error"] = str(problem)
        return finish(4, [f"error: {problem}"])
    except (SourceError, OSError, KeyError, json.JSONDecodeError) as problem:
        report["error"] = str(problem)
        return finish(2, [f"error: {problem}"])


if __name__ == "__main__":
    sys.exit(main())
