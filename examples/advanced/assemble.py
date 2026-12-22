#!/usr/bin/env python3
"""Turn the advanced example's frames into an animated WebP and a labelled false-colour sheet.

    python assemble.py FRAMES_DIR --loop loop.webp --sheet views.png
"""
import argparse
from pathlib import Path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Assemble hero-look frames into previews.")
    parser.add_argument("frames", type=Path)
    parser.add_argument("--loop", type=Path, required=True)
    parser.add_argument("--sheet", type=Path, required=True)
    parser.add_argument("--fps", type=int, default=12)
    args = parser.parse_args(argv)
    from PIL import Image, ImageDraw  # pillow

    paths = sorted(args.frames.glob("frame_*.png"))
    if not paths:
        parser.error("no frame_*.png files in the frames folder")
    loop = [Image.open(p).convert("RGB") for p in paths]
    args.loop.parent.mkdir(parents=True, exist_ok=True)
    loop[0].save(args.loop, save_all=True, append_images=loop[1:], duration=round(1000 / args.fps),
                 loop=0, quality=80, method=6)
    names = ("beauty", "normal", "nDotV", "range")
    views = [Image.open(args.frames / f"view_{n}.png").convert("RGB") for n in names]
    width, height = views[0].size
    sheet = Image.new("RGB", (width * len(views), height + 24), (24, 24, 24))
    draw = ImageDraw.Draw(sheet)
    for index, (name, view) in enumerate(zip(names, views)):
        sheet.paste(view, (index * width, 24))
        draw.text((index * width + 8, 6), name, fill=(235, 235, 235))
    if sheet.width > 960:
        sheet = sheet.resize((960, round(sheet.height * 960 / sheet.width)), Image.Resampling.LANCZOS)
    sheet.save(args.sheet, optimize=True)
    print(f"wrote {args.loop.name} ({len(loop)} frames) and {args.sheet.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
