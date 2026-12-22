import pytest

from glsl_source import SourceError, assemble, expand, parse_log, text_of


def write(folder, name, text):
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_include_keeps_origin_and_includes_once(tmp_path):
    write(tmp_path, "lib.glsl", "float one() { return 1.0; }\n")
    main = write(tmp_path, "main.frag", '#include "lib.glsl"\n#include "lib.glsl"\nvoid main() {}\n')
    lines = assemble(expand(main), "330")
    assert lines[0].text == "#version 330 core"
    assert [(l.file, l.number) for l in lines[1:]] == [("lib.glsl", 1), ("main.frag", 3)]


def test_circular_and_missing_include(tmp_path):
    write(tmp_path, "a.glsl", '#include "b.glsl"\n')
    write(tmp_path, "b.glsl", '#include "a.glsl"\n')
    with pytest.raises(SourceError, match="circular"):
        expand(tmp_path / "a.glsl")
    with pytest.raises(SourceError, match="not found"):
        expand(write(tmp_path, "c.glsl", '#include "gone.glsl"\n'))


def test_three_chunk_includes_are_untouched(tmp_path):
    path = write(tmp_path, "a.frag", "#include <common>\n")
    assert expand(path)[0].text == "#include <common>"


def test_defines_go_after_an_existing_version(tmp_path):
    path = write(tmp_path, "a.frag", "#version 300 es\nvoid main() {}\n")
    text = text_of(assemble(expand(path), "330", {"STEPS": "8"}))
    assert text.splitlines()[:2] == ["#version 300 es", "#define STEPS 8"]


def test_es_header(tmp_path):
    path = write(tmp_path, "a.frag", "void main() {}\n")
    assert text_of(assemble(expand(path), "300es")).startswith("#version 300 es\nprecision highp float;")
    with pytest.raises(SourceError):
        assemble(expand(path), "450")


@pytest.mark.parametrize("log", [
    "ERROR: 0:3: 'x' : undeclared identifier",           # AMD, ANGLE, Apple
    "0:3(11): error: `x' undeclared",                    # Mesa
    '0(3) : error C1008: undefined variable "x"',        # NVIDIA
])
def test_driver_log_dialects(tmp_path, log):
    path = write(tmp_path, "a.frag", "void main() {\n    float y = x;\n}\n")
    lines = assemble(expand(path), "330")            # header shifts compiled line 3 to file line 2
    found = parse_log("noise\n" + log, lines)
    assert (found[0].file, found[0].line) == ("a.frag", 2)
    assert "float y = x;" in found[0].format()
