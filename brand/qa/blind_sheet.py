#!/usr/bin/env python3
"""アイコンのブラインドテスト用シート。名前を出さず、順番を混ぜて番号だけを付ける。
使い方: blind_sheet.py <seed> <出力.png>  正解表は標準出力へ出す(画像側には書かない)。"""
import json, random, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parent.parent
seed, out = int(sys.argv[1]), sys.argv[2]
names = [i["name"] for i in json.loads((R / "icons/manifest.json").read_text())["icons"]]
random.Random(seed).shuffle(names)
h = '<body style="margin:24px;font:700 20px monospace;display:grid;grid-template-columns:repeat(6,190px);gap:32px 16px;color:#0F172A">'
for n, name in enumerate(names, 1):
    s = (R / f"icons/{name}.svg").read_text()
    s = s[:s.index("<title>")] + s[s.index("</title>") + 8:]
    h += f"<div>{n}<br>" + " ".join(s.replace("<svg", f'<svg width="{w}"', 1) for w in (96, 32, 16)) + "</div>"
with sync_playwright() as p:
    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1290, "height": 500}, device_scale_factor=1)
    g.set_content(h); g.screenshot(path=out); b.close()
print(json.dumps(dict(enumerate(names, 1))))
