#!/usr/bin/env python3
"""ポータルの実ブラウザ検証(3 幅の横スクロール・コンソールエラー・全操作)とスクリーンショット。"""
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

QA = Path(__file__).resolve().parent
REPO = QA.parent.parent
URL = (REPO / "brand/index.html").as_uri()
res, fails = [], []


def ok(name, cond, info=""):
    res.append(name)
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info else ""))
    if not cond:
        fails.append(name)


def overflow(g):
    return g.evaluate("document.documentElement.scrollWidth - innerWidth")


def spill(g):
    """枠からはみ出した文字・部品(意図した裁ち落としとスクロール枠は除く)。"""
    return g.evaluate("""() => [...document.querySelectorAll('main *, .topbar *')].filter(e => {
      if (e.closest('svg,.stage,.viewer,.gn-table-wrap,pre,.lyr,.vh,.pv,.ratio')) return false;
      const r = e.getBoundingClientRect(); if (!r.width) return false;
      return r.right > innerWidth + 1 || (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).display !== 'inline' && getComputedStyle(e).overflowX === 'visible');
    }).map(e => e.tagName + '.' + e.className + ':' + e.textContent.trim().slice(0, 24)).slice(0, 12)""")


def shot(g, sel, name, h, dy=0):
    g.evaluate("([s,dy]) => window.scrollTo({top: document.querySelector(s).getBoundingClientRect().top + scrollY + dy, behavior:'instant'})", [sel, dy])
    g.set_viewport_size({"width": g.viewport_size["width"], "height": h})
    g.evaluate("([s,dy]) => window.scrollTo({top: document.querySelector(s).getBoundingClientRect().top + scrollY + dy, behavior:'instant'})", [sel, dy])
    g.wait_for_timeout(500)
    g.screenshot(path=str(QA / name))


def join(paths, out, horiz=False):
    ims = [Image.open(x).convert("RGB") for x in paths]
    size = (sum(i.width for i in ims), max(i.height for i in ims)) if horiz else (ims[0].width, sum(i.height for i in ims))
    w, n = Image.new("RGB", size, "white"), 0
    for i in ims:
        w.paste(i, (n, 0) if horiz else (0, n)); n += i.width if horiz else i.height
    w.save(out)


def interact(g, w):
    clip = lambda: g.evaluate("navigator.clipboard.readText()")
    T = f"[{w}] "
    # ロゴ
    lab = g.locator("[data-lab=wm]")
    col = lambda: lab.locator(".lab-stage").evaluate("e => getComputedStyle(e).color")
    for bg, want in (("ink", "rgb(255, 255, 255)"), ("sky", "rgb(15, 23, 42)"), ("white", "rgb(15, 23, 42)")):
        lab.locator(f"[data-g=bg] [value={bg}]").click()
        ok(T + f"ロゴ背景 {bg}", col() == want)
        if bg == "sky":
            ok(T + "水色で墨に固定し 2.1:1 を表示", "2.1:1" in lab.locator(".lab-note").inner_text())
    for s in (88, 120, 180, 260):
        lab.locator(f"[data-g=w] [value='{s}']").click()
        ok(T + f"ワードマーク実寸 {s}px", abs(lab.locator(".mark").bounding_box()["width"] - s) < .6)
    lab.locator("[data-clear]").click()
    a, b = lab.locator(".clear").bounding_box(), lab.locator(".mark").bounding_box()
    ok(T + "余白ガイド = 高さの 0.5×", lab.locator(".clear i.t").is_visible() and abs((b["y"] - a["y"]) - b["height"] / 2) < .6)
    lab.locator("[data-svgcopy]").click(); g.wait_for_timeout(80)
    ok(T + "SVG コピー = 原版と一致", clip() == (REPO / "brand/masters/geneon-wordmark-master.svg").read_text())
    lg = g.locator("[data-lab=gm]")
    for s in (16, 24, 32, 48, 64):
        lg.locator(f"[data-g=w] [value='{s}']").click()
        ok(T + f"モノグラム実寸 {s}px", abs(lg.locator(".mark").bounding_box()["width"] - s) < .6)
    with g.expect_download() as d:
        lg.locator("[data-svgdl]").click()
    ok(T + "モノグラム SVG ダウンロード", Path(d.value.path()).read_text() == (REPO / "brand/masters/geneon-monogram-g-master.svg").read_text())
    # 色
    g.click("#t-sem"); ok(T + "Semantic タブ", g.locator("#p-sem").is_visible() and not g.locator("#p-prim").is_visible())
    g.click("#t-prim"); ok(T + "Primitive タブ", g.locator("#p-prim").is_visible())
    for i, want in ((0, "#38BDF8"), (1, "var(--gn-sky)")):
        g.locator("#p-prim .swt").first.locator("button").nth(i).click(); g.wait_for_timeout(80)
        ok(T + f"色コピー {want}", clip() == want)
    # 6 状態
    g.fill("#demo-f", "99"); g.click("#demo [type=submit]")
    ok(T + "Error 表示", g.get_attribute("#demo-f", "aria-invalid") == "true")
    g.fill("#demo-f", "5.8"); g.click("#demo [type=submit]")
    ok(T + "Loading 表示", g.locator("#demo-out .gn-skeleton").count() == 3)
    g.wait_for_selector("#demo-out .gn-kpi"); ok(T + "結果表示", True)
    g.click("#demo [type=reset]"); ok(T + "Empty 表示", g.locator("#demo-out .gn-empty").is_visible())
    # Configurator 3×3×3
    seen = set()
    for f in ("bpf", "patch", "array"):
        for s in ("mom", "fdtd", "sur"):
            for t in ("15", "20", "28"):
                for k, v in (("f", f), ("s", s), ("t", t)):
                    g.click(f"[data-cfg={k}] [value='{v}']")
                seen.add(g.evaluate("['#topo-p','#topo-m'].map(s=>document.querySelector(s).getAttribute('d')).join()+document.querySelector('#s11').innerHTML+document.querySelector('#cli').textContent+document.querySelector('#specs').textContent"))
                peak = float(g.locator("#specs dd").first.inner_text().replace("−", "-").split()[0])
                if peak > -int(t):
                    fails.append(f"{T}目標未達 {f}{s}{t} {peak}")
    ok(T + "Configurator 27 通りがすべて異なり目標を満たす", len(seen) == 27)
    for k, v in (("f", "patch"), ("s", "mom"), ("t", "20")):
        g.click(f"[data-cfg={k}] [value='{v}']")
    live = g.locator("#live").inner_text()
    ok(T + "実寸トークン表", f"{w}px" in live and "10px 10px 0px" in live)
    # 万博
    box = lambda: g.locator("#front").evaluate("e => [e.offsetLeft,e.offsetTop,e.offsetWidth,e.offsetHeight].join()")
    vis = lambda: g.evaluate("['#st-cu','#sw70','#sw95'].map(s => getComputedStyle(document.querySelector(s)).visibility === 'visible')")
    base = box()
    for d, want in (("25", [False, False, False]), ("70", [True, True, False]), ("95", [True, False, True])):
        g.click(f"#dens [value='{d}']")
        ok(T + f"密度 {d}%", vis() == want and box() == base)
    hit = g.evaluate("""() => { const l = document.querySelector('.front-wm').getBoundingClientRect();
      return [...document.querySelectorAll('.stage .gn-bubble')].length > 0 && [[l.left+2,l.top+2],[l.right-2,l.top+2],[l.left+2,l.bottom-2],[l.right-2,l.bottom-2]].every(([x,y]) => { const e = document.elementFromPoint(x,y); return !e || !!e.closest('#front'); }); }""")
    g.locator("#front").scroll_into_view_if_needed(); ok(T + "ロゴ 0.5× 聖域に装飾が入らない", hit)
    # 写真
    ok(T + "写真 4 点の読み込み", g.evaluate("[...document.querySelectorAll('.shot img')].every(i => i.complete && i.naturalWidth >= 480)"))
    g.click("[data-copy-el=cmd]"); g.wait_for_timeout(80); ok(T + "写真コマンドのコピー", clip().startswith("python3 scripts/prepare_brand_photo.py"))
    # 媒体
    for i in range(1, 5):
        g.click(f"#t-m{i}"); ok(T + f"媒体 軸 {i}", g.locator("#media [role=tabpanel]:visible").count() == 1 and g.locator(f"#p-m{i} tr").count() == 4)
        if overflow(g) > 0: fails.append(f"{T}媒体 {i} 横スクロール")
    g.click("#t-m1")
    # アイコン
    for v, n in (("em", 6), ("pcb", 6), ("ui", 6), ("all", 18)):
        g.click(f"[data-ic=cat] [value={v}]"); ok(T + f"アイコン分類 {v}", g.locator(".tile:visible").count() == n)
    for s in (16, 24, 32):
        g.click(f"[data-ic=size] [value='{s}']"); ok(T + f"アイコン {s}px", g.locator(".tile-i svg").first.bounding_box()["width"] == s)
    for c, want in (("sky", "rgb(56, 189, 248)"), ("ink", "rgb(15, 23, 42)"), ("white", "rgb(255, 255, 255)")):
        g.click(f"[data-ic=col] [value={c}]"); ok(T + f"アイコン面 {c}", g.locator(".tile-i").first.evaluate("e => getComputedStyle(e).backgroundColor") == want)
    bad = []
    for n in [i["name"] for i in json.loads((REPO / "brand/icons/manifest.json").read_text())["icons"]]:
        g.click(f"[data-icon={n}]"); g.wait_for_timeout(40)
        if clip() != (REPO / f"brand/icons/{n}.svg").read_text(): bad.append(n)
    ok(T + "18 点の SVG コピー = ファイルと一致", not bad, str(bad or ""))
    with g.expect_download() as d:
        g.click("#dl-sprite")
    ok(T + "sprite ダウンロード", Path(d.value.path()).read_bytes() == (REPO / "brand/icons/geneon-icons-sprite.svg").read_bytes())
    # 文書
    g.click("#t-d2"); ok(T + "DESIGN.md タブ", g.locator("#p-d2").is_visible() and not g.locator("#p-d1").is_visible())
    g.locator("#p-d2 [data-copy-doc]").click(); g.wait_for_timeout(80); ok(T + "DESIGN.md 全文コピー", clip() == (REPO / "DESIGN.md").read_text())
    g.click("#t-d1")
    for scope in (".hero", "#docs"):
        for n in ("brand.md", "DESIGN.md"):
            if scope == "#docs": g.click("#t-d1" if n == "brand.md" else "#t-d2")
            with g.expect_download() as d:
                g.locator(f"{scope} [data-dl-doc='{n}']").click()
            ok(T + f"{scope} {n} DL = バイト一致", Path(d.value.path()).read_bytes() == (REPO / n).read_bytes())
    g.click("#t-d1")
    g.locator(".hero [data-copy-doc]").click(); g.wait_for_timeout(80)
    ok(T + "brand.md コピー + トースト", clip() == (REPO / "brand.md").read_text() and g.get_attribute("#toast", "data-on") == "true")
    # 目次
    if w < 1024:
        ok(T + "ドロワー初期は閉", not g.locator("#side").is_visible())
        g.click("#menu"); g.wait_for_timeout(400); ok(T + "ドロワーを開く", g.locator("#side").is_visible() and g.get_attribute("#menu", "aria-expanded") == "true")
        g.keyboard.press("Escape"); g.wait_for_timeout(400); ok(T + "Esc で閉じる", not g.locator("#side").is_visible())
        g.click("#menu"); g.wait_for_timeout(400); g.mouse.click(w - 10, 400); g.wait_for_timeout(400); ok(T + "外側で閉じる", not g.locator("#side").is_visible())
    for i in ("voice", "logo", "color", "type", "configurator", "maximalism", "photo", "media", "icons", "docs", "overview"):
        if w < 1024: g.click("#menu"); g.wait_for_timeout(350)
        g.click(f"#side nav a[href='#{i}']"); g.wait_for_timeout(120)
        cur = g.evaluate("document.querySelector('#side a[aria-current]').hash")
        if cur != "#" + i: fails.append(f"{T}現在位置 {i} → {cur}")
    ok(T + "目次 11 節の移動と現在位置", not [f for f in fails if "現在位置" in f])


with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((1440, 900), (820, 1024), (390, 844)):
        c = b.new_context(viewport={"width": w, "height": h}, accept_downloads=True, reduced_motion="reduce", has_touch=w < 1000)
        c.grant_permissions(["clipboard-read", "clipboard-write"])
        g = c.new_page(); errs, net = [], []
        g.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") else None)
        g.on("pageerror", lambda e: errs.append(str(e)))
        g.on("request", lambda r: net.append(r.url) if r.url.startswith("http") else None)
        g.on("requestfailed", lambda r: errs.append("failed " + r.url))
        g.goto(URL); g.evaluate("document.fonts.ready"); g.wait_for_timeout(800)
        sw = g.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        ok(f"[{w}] 横スクロール 0", sw[0] <= sw[1], str(sw))
        s = spill(g); ok(f"[{w}] 枠からのはみ出し 0", not s, str(s or ""))
        fam = g.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/\"/g,''))")
        ok(f"[{w}] ローカル書体", {"IBM Plex Sans JP", "IBM Plex Mono", "LINE Seed JP"} <= set(fam))
        logo = g.evaluate("[...document.querySelectorAll('.side-logo svg,.topbar svg')].map(e => getComputedStyle(e).color)")
        ok(f"[{w}] 目次・ヘッダーのロゴが墨", set(logo) == {"rgb(15, 23, 42)"}, str(set(logo)))
        interact(g, w)
        sw = g.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        ok(f"[{w}] 操作後も横スクロール 0", sw[0] <= sw[1], str(sw))
        ok(f"[{w}] コンソールエラー 0・外部通信 0", not errs and not net, str((errs + net)[:5] or ""))
        g.wait_for_timeout(2200)
        if w == 1440:
            g.locator("[data-lab=wm] [data-g=w] [value='180']").click()
            shot(g, "#overview", "qa_desktop_01_hero_logo.png", 1200)
            a = QA / "qa_desktop_01_hero_logo.png"
            shot(g, "#logo", "_b.png", 1200); join([a, QA / "_b.png"], a)
            a = QA / "qa_desktop_02_configurator_expo.png"
            shot(g, "#configurator", a.name, 1400); shot(g, "#maximalism", "_b.png", 1000); join([a, QA / "_b.png"], a)
            a = QA / "qa_desktop_03_photo_media.png"
            shot(g, "#photo", a.name, 1000); g.click("#t-m3"); shot(g, "#media", "_b.png", 900); join([a, QA / "_b.png"], a)
            shot(g, "#icons", "qa_desktop_04_icons_18.png", 1000)
            if "--all" in sys.argv:
                H = g.evaluate("document.documentElement.scrollHeight")
                for i in range(0, H, 1600):
                    shot(g, "body", f"_full_{i // 1600:02d}.png", 1600, i)
                for i in range(1, 5):
                    g.click(f"#t-m{i}"); g.locator(f"#p-m{i} .mini").screenshot(path=str(QA / f"_mini{i}.png"))
        if w == 820 and "--all" in sys.argv:
            H, ims = g.evaluate("document.documentElement.scrollHeight"), []
            for j, y in enumerate(range(0, H, 2200)):
                shot(g, "body", f"_t{j}.png", 2200, y); ims.append(QA / f"_t{j}.png")
            for k in range(0, len(ims), 4): join(ims[k:k + 4], QA / f"_tab_{k // 4}.png", horiz=True)
        if w == 390:
            shot(g, "#overview", "qa_mobile_390.png", 2200)
            if "--all" in sys.argv:
                H = g.evaluate("document.documentElement.scrollHeight")
                for k in range(0, H // 8800 + 1):
                    ims = []
                    for j in range(4):
                        y = k * 8800 + j * 2200
                        if y < H:
                            shot(g, "body", f"_m{j}.png", 2200, y); ims.append(QA / f"_m{j}.png")
                    join(ims, QA / f"_mob_{k}.png", horiz=True)
        c.close()
    b.close()
print(f"\n{len(res)} checks, {len(fails)} fail", fails)
sys.exit(bool(fails))
