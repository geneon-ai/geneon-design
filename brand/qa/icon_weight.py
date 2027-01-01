#!/usr/bin/env python3
"""24 点の光学ウェイト(墨の面積比 %)を測る。中央値の 0.6〜1.5 倍から外れたら失敗。引数にパスを渡すと見本も保存する。"""
import io, json, statistics, sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parent.parent
names = [i["name"] for i in json.loads((R / "icons/manifest.json").read_text())["icons"]]
svg = {n: (R / f"icons/{n}.svg").read_text() for n in names}
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1200, "height": 120})
    g.set_content('<body style="margin:0;display:flex;align-items:start">' + "".join(svg[n].replace("<svg", '<svg width="48"', 1) for n in names))
    im = Image.open(io.BytesIO(g.screenshot())).convert("L")
    w = {n: 100 * sum((255 - v) * c for v, c in enumerate(im.crop((i * 48, 0, i * 48 + 48, 48)).histogram())) / 255 / 2304 for i, n in enumerate(names)}
    if len(sys.argv) > 1:
        g.set_viewport_size({"width": 1240, "height": 640})
        g.set_content('<body style="margin:16px;font:600 12px monospace;display:grid;grid-template-columns:repeat(8,144px);gap:16px 6px">' + "".join(
            f"<div>{n}<br>" + " ".join(svg[n].replace("<svg", f'<svg width="{s}"', 1) for s in (72, 24, 16)) + "</div>" for n in names))
        g.screenshot(path=sys.argv[1])
    b.close()
m = statistics.median(w.values())
bad = [n for n, v in w.items() if not .6 * m <= v <= 1.5 * m]
print(f"中央値 {m:.1f}%  最小 {min(w.values()):.1f}%  最大 {max(w.values()):.1f}%"); print({n: round(v, 1) for n, v in w.items()})
print("PASS" if not bad else f"FAIL {bad}"); sys.exit(bool(bad))
