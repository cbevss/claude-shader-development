"""Pure GLSL source handling: include expansion with a line map, and driver log parsing.

No OpenGL imports, so it is testable anywhere. Used by glsl_harness.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

INCLUDE_RE = re.compile(r'^\s*#include\s+"([^"]+)"\s*(?://.*)?$')

# Driver info-log dialects. Each yields (line number in the compiled source, message).
LOG_PATTERNS = (
    re.compile(r"^(?:ERROR|WARNING):\s*\d+:(?P<line>\d+):\s*(?P<msg>.*)$"),           # AMD, Apple, ANGLE, Intel
    re.compile(r"^\d+:(?P<line>\d+)\(\d+\):\s*(?P<msg>(?:error|warning).*)$"),        # Mesa
    re.compile(r"^\d+\((?P<line>\d+)\)\s*:\s*(?P<msg>(?:error|warning).*)$"),         # NVIDIA
)


class SourceError(ValueError):
    """A problem with the shader source itself, found before compiling."""


@dataclass(frozen=True)
class Line:
    text: str
    file: str
    number: int


@dataclass(frozen=True)
class Diagnostic:
    file: str
    line: int
    message: str
    source: str

    def format(self) -> str:
        where = f"{self.file}:{self.line}" if self.line else self.file
        tail = f"\n    > {self.source.strip()}" if self.source.strip() else ""
        return f"{where}: {self.message}{tail}"


def expand(path: Path, _stack: tuple[Path, ...] = (), _seen: set | None = None) -> list[Line]:
    """Inline `#include "relative/file.glsl"` directives, keeping the origin of every line.

    Each file is included once. Angle-bracket includes (three.js chunks) are left untouched.
    """
    path = Path(path).resolve()
    seen = set() if _seen is None else _seen
    if path in _stack:
        raise SourceError(f"circular include: {' -> '.join(p.name for p in (*_stack, path))}")
    if path in seen:
        return []
    seen.add(path)
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as missing:
        raise SourceError(f"file not found: {path.name}") from missing
    out: list[Line] = []
    for number, line in enumerate(text.splitlines(), 1):
        match = INCLUDE_RE.match(line)
        if match:
            out.extend(expand(path.parent / match.group(1), (*_stack, path), seen))
        else:
            out.append(Line(line, path.name, number))
    return out


def assemble(lines: list[Line], dialect: str, defines: dict[str, str] | None = None) -> list[Line]:
    """Prepend the version header for `dialect` ("330" or "300es") unless the source has its own."""
    header: list[str] = []
    body = list(lines)
    own_version = next((i for i, l in enumerate(body) if l.text.lstrip().startswith("#version")), None)
    if own_version is None:
        if dialect == "330":
            header.append("#version 330 core")
        elif dialect == "300es":
            header += ["#version 300 es", "precision highp float;", "precision highp int;"]
        else:
            raise SourceError(f"unknown dialect {dialect!r}; use 330 or 300es")
    insert = [f"#define {k} {v}".rstrip() for k, v in (defines or {}).items()]
    if own_version is None:
        return [Line(t, "<header>", 0) for t in header + insert] + body
    head = body[: own_version + 1]
    return head + [Line(t, "<define>", 0) for t in insert] + body[own_version + 1:]


def text_of(lines: list[Line]) -> str:
    return "\n".join(l.text for l in lines) + "\n"


def parse_log(log: str, lines: list[Line]) -> list[Diagnostic]:
    """Map a driver info log back to the original files and line numbers."""
    found: list[Diagnostic] = []
    for raw in log.splitlines():
        entry = raw.strip().strip("\x00")
        for pattern in LOG_PATTERNS:
            match = pattern.match(entry)
            if not match:
                continue
            number = int(match.group("line"))
            message = match.group("msg").strip()
            if 1 <= number <= len(lines):
                origin = lines[number - 1]
                found.append(Diagnostic(origin.file, origin.number, message, origin.text))
            else:
                found.append(Diagnostic("<unknown>", number, message, ""))
            break
    return found
