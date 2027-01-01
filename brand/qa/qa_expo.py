#!/usr/bin/env python3
"""06 の重なり吹き出しステージの実測と、70% / 95% の比較画像。"""
import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
QA = Path(__file__).resolve().parent
JS = """id => { const st = document.querySelector('#stage').getBoundingClientRect(), fr = document.querySelector('#front').getBoundingClientRect();
  const b = [...document.querySelectorAll(id + ' .gn-bubble')].map(e => Object.assign(e.getBoundingClientRect(), { n: e.textContent + ' ' + e.style.left + ' ' + e.style.top }));
  const vis = b.filter(r => r.right > st.left + 8 && r.left < st.right - 8 && r.bottom > st.top + 8 && r.top < st.bottom - 8 && !(r.left > fr.left && r.right < fr.right && r.top > fr.top && r.bottom < fr.bottom));
  const hit = (p, q) => p !== q && p.left < q.right - 4 && q.left < p.right - 4 && p.top < q.bottom - 4 && q.top < p.bottom - 4;
  let clean = true; for (let x = fr.left + 2; x < fr.right - 2; x += 12) for (let y = fr.top + 2; y < fr.bottom - 2; y += 12) { const e = document.elementFromPoint(x, y); if (!e || !e.closest('#front')) clean = false; }
  return { total: b.length, visible: vis.length, overlapped: vis.filter(r => vis.some(q => hit(r, q))).length, clean, alone: vis.filter(r => !vis.some(q => hit(r, q))).map(r => r.n) }; }"""
bad = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in (1440, 820, 390):
        g = b.new_page(viewport={"width": w, "height": 1000}, reduced_motion="reduce")
        g.goto((QA.parent / "index.html").as_uri()); g.evaluate("document.fonts.ready"); g.wait_for_timeout(400)
        g.locator("#stage").evaluate("e => window.scrollTo({top: e.getBoundingClientRect().top + scrollY - 80, behavior: 'instant'})")
        ims = []
        for d, lo, hi in (("70", 14, 18), ("95", 28, 99)):
            g.click(f"#dens [value='{d}']")
            g.locator("#stage").evaluate("e => window.scrollTo({top: e.getBoundingClientRect().top + scrollY - 80, behavior: 'instant'})"); g.wait_for_timeout(100)
            r = g.evaluate(JS, f"#sw{d}"); ok = lo <= r["visible"] <= hi and r["overlapped"] == r["visible"] and r["clean"]
            bad += not ok; print("PASS" if ok else "FAIL", w, d, r)
            f = QA / f"_{w}_{d}.png"; g.locator("#stage").screenshot(path=str(f)); ims.append(Image.open(f).convert("RGB"))
        horiz = w == 390
        o = Image.new("RGB", (sum(i.width for i in ims) + 16, ims[0].height) if horiz else (ims[0].width, sum(i.height for i in ims) + 16), "white")
        o.paste(ims[0], (0, 0)); o.paste(ims[1], (ims[0].width + 16, 0) if horiz else (0, ims[0].height + 16))
        o.save(QA / ("qa_expo_swarm_compare.png" if w == 1440 else f"_expo_{w}.png"))
    b.close()
sys.exit(bool(bad))
