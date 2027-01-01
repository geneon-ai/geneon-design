#!/usr/bin/env python3
"""Official Geneon Brand Photo Processor (T1 Architectural Duotone & T2 45-deg Halftone + Ink Contour).

Usage:
  python3 design/scripts/prepare_brand_photo.py input.jpg --out-dir ./processed --mode both --paper sky
"""
import argparse, math
from pathlib import Path
from PIL import Image, ImageChops, ImageFilter, ImageOps

INK = (15, 23, 42)      # #0F172A
SKY = (56, 189, 248)    # #38BDF8
W   = (255, 255, 255)   # #FFFFFF

def preprocess(img_path: Path, max_w: int = 1800) -> Image.Image:
    im = Image.open(img_path).convert("L")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    return ImageOps.autocontrast(im, cutoff=2)

def bake_t1(gray: Image.Image, lo_sky: int = 92, lo_white: int = 188) -> Image.Image:
    """T1 Architectural Duotone: crisp 3-stop hard quantization (#0F172A / #38BDF8 / #FFFFFF)."""
    g = gray.filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGB", g.size, INK)
    for lo, col in ((lo_sky, SKY), (lo_white, W)):
        out.paste(col, mask=g.point(lambda v, t=lo: 255 if v >= t else 0))
    return out

def bake_t2(gray: Image.Image, pitch: int = 15, paper=SKY) -> Image.Image:
    """T2 45-deg Halftone Screen + Crisp Ink Contour (2x supersampled cosine screen + FIND_EDGES)."""
    g = gray.point(lambda v: round(255 * (v / 255.0) ** 0.5))
    s = 2
    w, h = g.width * s, g.height * s
    n = round(pitch * s * math.sqrt(2))
    cell = Image.new("L", (n, n))
    cell.putdata([
        int(127.5 + 127 * math.cos(2 * math.pi * x / n) * math.cos(2 * math.pi * y / n))
        for y in range(n) for x in range(n)
    ])
    row = Image.new("L", (w, n))
    for x in range(0, w, n):
        row.paste(cell, (x, 0))
    scr = Image.new("L", (w, h))
    for y in range(0, h, n):
        scr.paste(row, (0, y))
    big = g.filter(ImageFilter.GaussianBlur(2)).resize((w, h), Image.BICUBIC)
    dots = ImageChops.subtract(big, scr, 1, 128).point(lambda v: 255 if v >= 128 else 0)
    edge = (
        g.filter(ImageFilter.GaussianBlur(2.2))
        .filter(ImageFilter.FIND_EDGES)
        .point(lambda v: 0 if v > 40 else 255)
        .filter(ImageFilter.MinFilter(3))
        .resize((w, h))
    )
    mask = ImageChops.darker(dots, edge).resize(g.size, Image.LANCZOS)
    out = Image.new("RGB", g.size, INK)
    out.paste(paper, mask=mask)
    return out

def main():
    ap = argparse.ArgumentParser(description="Bake Geneon T1/T2 brand photos.")
    ap.add_argument("input", type=Path)
    ap.add_argument("--out-dir", type=Path, default=Path("."))
    ap.add_argument("--mode", choices=("t1", "t2", "both"), default="both")
    ap.add_argument("--paper", choices=("sky", "white"), default="sky")
    ap.add_argument("--preset", choices=("default", "trace", "scope"), default="default")
    ap.add_argument("--pitch", type=int, default=15)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    gray = preprocess(args.input)
    stem = args.input.stem
    lo_sky = 66 if args.preset == "trace" else 92
    lo_white = 218 if args.preset in ("trace", "scope") else 188
    paper = SKY if args.paper == "sky" else W

    if args.mode in ("t1", "both"):
        p1 = args.out_dir / f"t1_{stem}.png"
        bake_t1(gray, lo_sky, lo_white).save(p1, optimize=True)
        print("Wrote", p1)
    if args.mode in ("t2", "both"):
        p2 = args.out_dir / f"t2_{stem}.png"
        bake_t2(gray, args.pitch, paper).save(p2, optimize=True)
        print("Wrote", p2)

if __name__ == "__main__":
    main()
