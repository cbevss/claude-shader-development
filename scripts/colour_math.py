#!/usr/bin/env python3
"""Colour and reflectance maths used to check shader output by hand.

    python colour_math.py hex 2a6fdb          sRGB hex to the linear values a shader needs
    python colour_math.py f0 1.5              normal-incidence reflectance for an IOR
    python colour_math.py fresnel 0.2 --ior 1.5   Schlick and exact dielectric Fresnel at cos(theta)
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def srgb_to_linear(c: float) -> float:
    """sRGB electro-optical transfer function (the decode applied to colour textures and hex colours)."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb(c: float) -> float:
    """Inverse: encode a linear value for an sRGB display."""
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1.0 / 2.4) - 0.055


def hex_to_linear(text: str) -> tuple[float, float, float]:
    raw = text.lstrip("#")
    if len(raw) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in raw):
        raise ValueError(f"expected six hex digits, got {text!r}")
    return tuple(srgb_to_linear(int(raw[i:i + 2], 16) / 255.0) for i in (0, 2, 4))  # type: ignore[return-value]


def luminance(rgb) -> float:
    """Relative luminance of LINEAR Rec.709 / sRGB primaries."""
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def f0_from_ior(ior: float, outside: float = 1.0) -> float:
    return ((ior - outside) / (ior + outside)) ** 2


def schlick(cos_theta: float, f0: float) -> float:
    return f0 + (1.0 - f0) * (1.0 - min(max(cos_theta, 0.0), 1.0)) ** 5


def fresnel_dielectric(cos_theta: float, ior: float) -> float:
    """Exact unpolarised Fresnel reflectance entering a dielectric from air."""
    cos_i = min(max(cos_theta, 0.0), 1.0)
    sin_t2 = (1.0 - cos_i * cos_i) / (ior * ior)
    if sin_t2 >= 1.0:
        return 1.0
    cos_t = math.sqrt(1.0 - sin_t2)
    rs = (cos_i - ior * cos_t) / (cos_i + ior * cos_t)
    rp = (ior * cos_i - cos_t) / (ior * cos_i + cos_t)
    return 0.5 * (rs * rs + rp * rp)


def rim(cos_theta: float, power: float) -> float:
    """The artistic rim term used by this skill's shaders: (1 - N.V) ** power."""
    return (1.0 - min(max(cos_theta, 0.0), 1.0)) ** power


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Colour and Fresnel values for checking shaders.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("hex", help="sRGB hex to linear RGB").add_argument("value")
    sub.add_parser("f0", help="reflectance at normal incidence").add_argument("ior", type=float)
    fr = sub.add_parser("fresnel", help="Fresnel at a cosine of the view angle")
    fr.add_argument("cos_theta", type=float)
    fr.add_argument("--ior", type=float, default=1.5)
    args = parser.parse_args(argv)
    try:
        if args.command == "hex":
            linear = hex_to_linear(args.value)
            result = {"linear": [round(v, 6) for v in linear], "luminance": round(luminance(linear), 6)}
        elif args.command == "f0":
            result = {"ior": args.ior, "f0": round(f0_from_ior(args.ior), 6)}
        else:
            result = {
                "exact": round(fresnel_dielectric(args.cos_theta, args.ior), 6),
                "schlick": round(schlick(args.cos_theta, f0_from_ior(args.ior)), 6),
            }
    except (ValueError, ZeroDivisionError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
