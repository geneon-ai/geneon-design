#!/usr/bin/env python3
"""06 のステージ(重なり・聖域・水色の露出・語の反復)、05 のコンソール(黄の面積)、08 軸 3 の水色を実測する。
水色の露出は L0 の地だけを数える(写真の中の水色は、写真を墨で塗ってから撮るので入らない)。"""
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
from collections import Counter
import io
bad = 0


def share(png, hit):
    """hit(r, g, b) を満たす画素の割合(%)。"""
    im = Image.open(io.BytesIO(png)).convert("RGB")
    return 100 * sum(n for n, c in im.getcolors(im.width * im.height) if hit(*c)) / (im.width * im.height)


BLACK = """q => document.querySelectorAll(q).forEach(i => { i.dataset.h = i.getAttribute('href'); i.setAttribute('href', "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='640' height='480'%3E%3Crect width='640' height='480'/%3E%3C/svg%3E"); })"""
SKY = lambda r, g, b: 50 <= r <= 250 and g >= 185 and b >= 240 and b - r >= 5  # 地の水色と、その上の方眼線(水色〜淡色)
YEL = lambda r, g, b: r > 180 and g > 140 and b < 110 and r - b > 90
with sync_playwright() as p:
    b = p.chromium.launch()
    for w in [int(a) for a in sys.argv[1:]] or (1440, 820, 390):  # 幅を渡すと並列に回せる
        g = b.new_page(viewport={"width": w, "height": 1000}, reduced_motion="reduce")
        g.goto((QA.parent / "index.html").as_uri()); g.evaluate("document.fonts.ready"); g.wait_for_timeout(400)
        g.locator("#stage").evaluate("e => window.scrollTo({top: e.getBoundingClientRect().top + scrollY - 80, behavior: 'instant'})")
        ims = []
        for d, lo, hi in (("70", 14, 18), ("95", 28 if w > 640 else 18, 99)):
            g.click(f"#dens [value='{d}']")
            g.locator("#stage").evaluate("e => window.scrollTo({top: e.getBoundingClientRect().top + scrollY - 80, behavior: 'instant'})"); g.wait_for_timeout(100)
            r = g.evaluate(JS, f"#sw{d}"); ok = lo <= r["visible"] <= hi and r["overlapped"] == r["visible"] and r["clean"]
            words = Counter(g.locator(f"#sw{d} .gn-bubble").all_inner_texts()).most_common(1)[0]
            g.evaluate(BLACK, ".stage image"); g.wait_for_timeout(150)
            r["sky"] = round(share(g.locator("#stage").screenshot(), SKY), 1); r["word"] = words
            g.evaluate("document.querySelectorAll('.stage image').forEach(i => i.setAttribute('href', i.dataset.h))"); g.wait_for_timeout(150)
            ok = ok and r["sky"] >= 35 and words[1] <= 4
            bad += not ok; print("PASS" if ok else "FAIL", w, d, r)
            f = QA / f"_{w}_{d}.png"; g.locator("#stage").screenshot(path=str(f)); ims.append(Image.open(f).convert("RGB"))
        for k in ("dark", "light", "brand"):
            g.click(f"#skin [value={k}]"); g.mouse.move(2, 2)
            v = [share(g.locator("#con").screenshot(), YEL)]
            if k != "brand":
                for q in ("bpf", "array", "patch"):
                    g.click(f"[data-cfg=f] [value={q}]"); v.append(share(g.locator("#con").screenshot(), YEL))
                bad += max(v) > 3
            print("参考" if k == "brand" else "PASS" if max(v) <= 3 else "FAIL", w, k, "黄の面積 %", [round(x, 2) for x in v])
        if w == 1440:
            g.click("#t-m3"); g.evaluate(BLACK, "#p-m3 image"); g.wait_for_timeout(200)
            m = Image.open(io.BytesIO(g.locator("#p-m3 .mini svg").first.screenshot())).convert("RGB"); z = m.width / 720
            for n, q in (("ポスター", (28, 20, 308, 436)), ("OGP", (348, 92, 692, 272))):  # 紙面の枠(viewBox 720×456 の座標)だけを切り出す
                f = io.BytesIO(); m.crop([round(v * z) for v in q]).save(f, "PNG")
                v = share(f.getvalue(), SKY); bad += v < 35; print("PASS" if v >= 35 else "FAIL", n, "水色 %", round(v, 1))
        horiz = w == 390
        o = Image.new("RGB", (sum(i.width for i in ims) + 16, ims[0].height) if horiz else (ims[0].width, sum(i.height for i in ims) + 16), "white")
        o.paste(ims[0], (0, 0)); o.paste(ims[1], (ims[0].width + 16, 0) if horiz else (0, ims[0].height + 16))
        o.save(QA / ("qa_expo_swarm_compare.png" if w == 1440 else f"_expo_{w}.png"))
    b.close()
sys.exit(bool(bad))
