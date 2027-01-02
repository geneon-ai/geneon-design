#!/usr/bin/env python3
"""Automated SSOT verifier for standalone geneon-design repo (v1.2.0)."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
_audit_env = os.environ.get("SVG_AUDIT_SCRIPT")
AUDIT = Path(_audit_env) if _audit_env else (Path.home() / ".gemini/config/skills/logo-design/scripts/svg_audit.py")

EXPECTED_ICONS = [
    "em-patch", "em-meander", "em-s11", "em-wave", "em-grid64", "em-port50",
    "pcb-gerber", "pcb-via", "pcb-layer", "pcb-silk", "pcb-sma", "pcb-verify",
    "ui-generate", "ui-speed", "ui-spec", "ui-export", "ui-cli", "ui-demo",
    "app-copy", "app-download", "app-close", "app-search", "app-settings", "app-play",
]


def rel_lum(hex_c: str) -> float:
    h = hex_c.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(c1: str, c2: str) -> float:
    l1, l2 = sorted([rel_lum(c1), rel_lum(c2)], reverse=True)
    return round((l1 + 0.05) / (l2 + 0.05), 1)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict-full", action="store_true", help="Require 18 icons + sprite + portal HTML")
    args = ap.parse_args()

    errs = []
    tokens = json.loads((REPO / "tokens/tokens.json").read_text())
    media = json.loads((REPO / "tokens/media-tokens.json").read_text())
    ver = tokens["meta"]["version"]

    if media.get("version") != ver:
        errs.append(f"media-tokens.json version {media.get('version')} != {ver}")

    for rel in ("brand.md", "DESIGN.md", "llms.txt", "skills/geneon-design-knowledge/SKILL.md"):
        p = REPO / rel
        if not p.exists():
            errs.append(f"Missing doc: {rel}")
        elif ver not in p.read_text():
            errs.append(f"Version {ver} missing in {rel}")

    css_txt = (REPO / "tokens/tokens.css").read_text()
    tw_txt = (REPO / "tokens/tailwind.theme.css").read_text()
    for key, css_var in [("sky", "--gn-sky"), ("ink", "--gn-ink"), ("white", "--gn-white"), ("yellow", "--gn-yellow")]:
        hx = tokens["color"]["brand"][key]["$value"]
        if f"{css_var}: {hx}" not in css_txt:
            errs.append(f"CSS token mismatch for {css_var} ({hx})")
        if hx not in tw_txt:
            errs.append(f"Tailwind theme missing {hx} for {key}")
        if media["colors"].get(key) != hx:
            errs.append(f"media-tokens.json color mismatch for {key} ({hx})")

    sky_hex = tokens["color"]["brand"]["sky"]["$value"]
    yel_hex = tokens["color"]["brand"]["yellow"]["$value"]
    wcag_expected = {
        "inkOnWhite": contrast("#0F172A", "#FFFFFF"),
        "inkOnSky": contrast("#0F172A", sky_hex),
        "inkOnYellow": contrast("#0F172A", yel_hex),
        "whiteOnInk": contrast("#FFFFFF", "#0F172A"),
        "whiteOnSky_FORBIDDEN": contrast("#FFFFFF", sky_hex),
    }
    for k, val in wcag_expected.items():
        if tokens["color"]["wcagContrast"].get(k) != val:
            errs.append(f"tokens.json WCAG mismatch for {k}: expected {val}")
        if media["wcagContrast"].get(k) != val:
            errs.append(f"media-tokens.json WCAG mismatch for {k}: expected {val}")

    # Pure vector masters
    masters_dir = REPO / "brand/masters"
    for master in ("geneon-wordmark-master.svg", "geneon-monogram-g-master.svg"):
        p = masters_dir / master
        if not p.exists():
            errs.append(f"Missing master SVG: {master}")
            continue
        if "<text" in p.read_text().lower():
            errs.append(f"Live <text> in master {master}")
        if AUDIT.exists():
            r = subprocess.run(["python3", str(AUDIT), str(p)], capture_output=True, text=True)
            if r.returncode != 0 or "100/100" not in r.stdout:
                errs.append(f"svg_audit failed on master {master}")

    # Generated logo variants
    gen_dir = REPO / "brand/generated"
    for fn in (
        "geneon-wordmark-ink.svg", "geneon-wordmark-white.svg", "geneon-wordmark-sky.svg", "geneon-wordmark-black.svg",
        "geneon-monogram-g-ink.svg", "geneon-monogram-g-white.svg", "geneon-monogram-g-sky.svg", "geneon-monogram-g-black.svg",
    ):
        p = gen_dir / "svg" / fn
        if not p.exists():
            errs.append(f"Missing generated SVG: {fn}")
        elif "<text" in p.read_text().lower():
            errs.append(f"Live <text> in {fn}")

    for req_web in ("favicon.ico", "favicon-16.png", "favicon-32.png", "apple-touch-icon.png", "icon-192.png", "icon-512.png", "site.webmanifest", "head-snippet.html"):
        if not (gen_dir / "web-icons" / req_web).exists():
            errs.append(f"Missing web-icon: {req_web}")

    png_count = len(list((gen_dir / "png").glob("*.png")))
    if png_count < 15:
        errs.append(f"Expected >= 15 PNGs, found {png_count}")

    if not (gen_dir / "manifest.json").exists():
        errs.append("Missing brand/generated/manifest.json")

    # CSS anti-slop checks
    low_css = css_txt.lower()
    for bad in ("#1d4ed8", "#1e40af", "linear-gradient(", "radial-gradient("):
        if bad in low_css:
            errs.append(f"Banned construct '{bad}' in tokens.css")
    for m in re.finditer(r"box-shadow\s*:\s*([^;}{]+)", low_css):
        val = m.group(1).strip()
        if val == "none" or val.startswith("var("):
            continue
        nums = re.findall(r"(-?\d+(?:\.\d+)?)px", val)
        if len(nums) >= 3 and float(nums[2]) > 0:
            errs.append(f"Blurred shadow in tokens.css: {val}")

    # 18 Custom Icons & Portal checks
    icons_dir = REPO / "brand/icons"
    icon_svgs = sorted([p.stem for p in icons_dir.glob("*.svg") if p.name != "geneon-icons-sprite.svg"])
    has_sprite = (icons_dir / "geneon-icons-sprite.svg").exists()
    has_icon_manifest = (icons_dir / "manifest.json").exists()

    brand_portal = REPO / "brand/index.html"
    docs_portal = REPO / "docs/index.html"
    has_portal = brand_portal.exists() and docs_portal.exists()
    portal_synced = (
        has_portal
        and hashlib.sha256(brand_portal.read_bytes()).hexdigest()
        == hashlib.sha256(docs_portal.read_bytes()).hexdigest()
    )

    if args.strict_full:
        missing_icons = [n for n in EXPECTED_ICONS if n not in icon_svgs]
        if missing_icons:
            errs.append(f"Missing custom icons: {missing_icons}")
        for n in icon_svgs:
            t = (icons_dir / f"{n}.svg").read_text()
            if "<text" in t.lower():
                errs.append(f"Live <text> in icon {n}.svg")
            if 'viewBox="0 0 24 24"' not in t:
                errs.append(f"Icon {n}.svg missing viewBox=\"0 0 24 24\"")
        if not has_sprite:
            errs.append("Missing brand/icons/geneon-icons-sprite.svg")
        if not has_icon_manifest:
            errs.append("Missing brand/icons/manifest.json")
        if not has_portal:
            errs.append("Missing brand/index.html or docs/index.html")
        elif not portal_synced:
            errs.append("brand/index.html and docs/index.html are out of sync")

    report = {
        "repo": str(REPO),
        "version": ver,
        "wcag_verified": wcag_expected,
        "master_svg_count": len(list(masters_dir.glob("*.svg"))),
        "generated_svg_count": len(list((gen_dir / "svg").glob("*.svg"))),
        "generated_png_count": png_count,
        "web_icon_count": len(list((gen_dir / "web-icons").iterdir())),
        "custom_icon_count": len(icon_svgs),
        "has_icon_sprite": has_sprite,
        "has_icon_manifest": has_icon_manifest,
        "has_portal": has_portal,
        "portal_synced": portal_synced,
        "errors": errs,
        "pass": len(errs) == 0,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errs else 1


if __name__ == "__main__":
    sys.exit(main())
