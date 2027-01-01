#!/usr/bin/env python3
"""ブランドガイドポータルの決定論的ビルド。

brand.md / DESIGN.md / tokens/* / brand/masters/* / brand/icons/* / assets/photos/* を読み、
brand/portal_src/ の雛形へ流し込んで brand/index.html と docs/index.html へ同じバイト列を書く。
文言の正本は Markdown 側。見出しや表が見つからなければ、黙って欠けさせずに止まる。
"""
import base64
import html
import io
import json
import re
from pathlib import Path
from urllib.parse import quote

from PIL import Image

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "brand/portal_src"
MAX_BYTES = 500_000


def rd(p: str) -> str:
    return (REPO / p).read_text(encoding="utf-8")


BRAND, DESIGN = rd("brand.md"), rd("DESIGN.md")
TOK = json.loads(rd("tokens/tokens.json"))
CSS_TOKENS = rd("tokens/tokens.css")
ICONS = json.loads(rd("brand/icons/manifest.json"))["icons"]
COL = TOK["color"]
VERSION = TOK["meta"]["version"]
esc = html.escape


# ---------- Markdown(正本 2 文書が使う記法だけ) ----------
def inline(s: str) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{esc(m[1], quote=False)}</code>")
        return f"\0{len(codes) - 1}\0"

    s = esc(re.sub(r"`([^`]+)`", keep, s), quote=False)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)]+)\)", r'<a href="\2">\1</a>', s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)  # リポ内相対リンクは公開先で切れるので文字だけ残す
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\0(\d+)\0", lambda m: codes[int(m[1])], s)


def cells(line: str) -> list[str]:
    """表の 1 行を分ける。`|E(x,y)|` のようなコード内の縦棒では分けない。"""
    return [c.strip() for c in re.split(r"\|(?=(?:[^`]*`[^`]*`)*[^`]*$)", line.strip().strip("|"))]


def table(rows: list[list[str]], cls: str = "") -> str:
    head = "".join(f"<th scope=\"col\">{inline(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
    return (f'<div class="gn-table-wrap" tabindex="0" role="region" aria-label="表"><table class="gn-table {cls}">'
            f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


def md(text: str) -> str:
    out, lines, i = [], text.strip("\n").split("\n"), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("```"):
            j = next(k for k in range(i + 1, len(lines)) if lines[k].startswith("```"))
            out.append(f'<pre tabindex="0">{esc(chr(10).join(lines[i + 1:j]), quote=False)}</pre>')
            i = j + 1
        elif m := re.match(r"(#{1,4}) (.*)", ln):
            n = len(m[1])
            out.append(f'<p class="md-h1">{inline(m[2])}</p>' if n == 1 else f"<h{n + 1}>{inline(m[2])}</h{n + 1}>")
            i += 1
        elif re.fullmatch(r"-{3,}", ln.strip()):
            out.append("<hr>")
            i += 1
        elif ln.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append(table([cells(x) for x in (lines[i], *lines[i + 2:j])]))
            i = j
        elif ln.startswith(">"):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            out.append("<blockquote>" + "".join(f"<p>{inline(x[1:].strip())}</p>" for x in lines[i:j]) + "</blockquote>")
            i = j
        elif m := re.match(r"(-|\d+\.) ", ln):
            tag = "ul" if m[1] == "-" else "ol"
            items: list[list] = []
            while i < len(lines) and (re.match(r"(-|\d+\.) ", lines[i]) or re.match(r"\s+(- )?\S", lines[i])):
                if lines[i].startswith(" "):
                    items[-1][1].append(re.sub(r"^\s*(- )?", "", lines[i]))
                else:
                    items.append([re.sub(r"^(-|\d+\.) ", "", lines[i]), []])
                i += 1
            out.append(f"<{tag}>" + "".join(
                f"<li>{inline(a)}" + ("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in b) + "</ul>" if b else "") + "</li>"
                for a, b in items) + f"</{tag}>")
        else:
            j = i
            while j < len(lines) and lines[j].strip() and not re.match(r"[#>|`-]", lines[j]):
                j += 1
            j = max(j, i + 1)
            out.append(f"<p>{inline(' '.join(lines[i:j]))}</p>")
            i = j
    return "\n".join(out)


def sec(text: str, start: str) -> str:
    """start で始まる見出しの本文(同じか上位の次の見出しまで)。"""
    lines = text.split("\n")
    at = [i for i, x in enumerate(lines) if x.startswith("#") and x.lstrip("# ").startswith(start)]
    if len(at) != 1:
        raise SystemExit(f"正本の見出し「{start}」が {len(at)} 件: 構成が変わっています")
    lv = len(lines[at[0]]) - len(lines[at[0]].lstrip("#"))
    end = next((i for i in range(at[0] + 1, len(lines)) if re.match(rf"#{{1,{lv}}} ", lines[i])), len(lines))
    return re.sub(r"\n-{3,}\s*$", "\n", "\n".join(lines[at[0] + 1:end]))  # 節の区切り線は落とす


def tbl(text: str, nth: int = 0) -> list[list[str]]:
    blocks = re.findall(r"(?:^\|.*\n?)+", text, re.M)
    rows = [cells(x) for x in blocks[nth].strip().split("\n")]
    return [rows[0]] + rows[2:]


def items(text: str) -> list[str]:
    got = [m[1] for m in re.finditer(r"^(?:-|\d+\.) (.*(?:\n\s+.*)*)", text, re.M)]
    if not got:
        raise SystemExit("正本の箇条書きが見つかりません")
    return got


# ---------- 素材 ----------
INK_SKY_WHITE = [(15, 23, 42), (56, 189, 248), (255, 255, 255), (36, 106, 145), (156, 222, 252)]  # 4 色の内の 3 値＋縁の中間 2 色


def photo(name: str, box: tuple, size: tuple, baked: bool = False) -> str:
    im = Image.open(REPO / "assets/photos" / name).convert("RGB").crop(box).resize(size, Image.LANCZOS)
    b = io.BytesIO()
    if baked:  # ブランド色そのものの固定パレットへ戻す(自動減色だと墨が青へずれる)
        pal = Image.new("P", (1, 1))
        pal.putpalette([v for c in INK_SKY_WHITE for v in c])
        im.quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB").save(b, "WEBP", lossless=True, quality=100, method=6)
    else:
        im.save(b, "WEBP", quality=58, method=6)
    return f"data:image/webp;base64,{base64.b64encode(b.getvalue()).decode()}"


def inner(svg: str) -> str:
    return re.search(r"</title>(.*)</svg>", svg, re.S)[1]


WM, GM = rd("brand/masters/geneon-wordmark-master.svg"), rd("brand/masters/geneon-monogram-g-master.svg")
# 原版 960×240 の字形の外接矩形は (98.5, 37)–(861.5, 203)。余白を除いた 763×166 で使う。
SYMBOLS = (f'<symbol id="wm" viewBox="98.5 37 763 166" fill="currentColor">{inner(WM)}</symbol>'
           f'<symbol id="gm" viewBox="0 0 256 256" fill="currentColor">{inner(GM)}</symbol>')
SPRITE = rd("brand/icons/geneon-icons-sprite.svg")

FONT_FILES = [
    ("IBM Plex Sans JP", "400", "IBMPlexSansJP-Regular"), ("IBM Plex Sans JP", "500", "IBMPlexSansJP-Medium"),
    ("IBM Plex Sans JP", "600 700", "IBMPlexSansJP-Bold"), ("IBM Plex Mono", "400", "IBMPlexMono-Regular"),
    ("IBM Plex Mono", "500 600", "IBMPlexMono-SemiBold"), ("IBM Plex Mono", "700", "IBMPlexMono-Bold"),
    ("JetBrains Mono", "400 700", "JetBrainsMono-Variable"), ("LINE Seed JP", "700", "LINESeedJP-ExtraBold"),
]


def fonts() -> str:
    for *_, f in FONT_FILES:
        assert (REPO / f"assets/fonts/{f}.ttf").exists(), f
    return "\n".join(
        f"@font-face{{font-family:'{fam}';font-weight:{w};font-display:swap;"
        f"src:url('../assets/fonts/{f}.ttf') format('truetype'),local('{fam}')}}" for fam, w, f in FONT_FILES) + (
        # Plex Sans JP の「°」は全角幅で間が空くので、この 1 字だけ Plex Mono を使う
        "\n@font-face{font-family:'IBM Plex Sans JP';font-weight:400 700;unicode-range:U+B0;src:url('../assets/fonts/IBMPlexMono-Regular.ttf') format('truetype')}")


# ---------- 各節 ----------
NAV = [("overview", "00", "概要"), ("voice", "01", "方針とトーン"), ("logo", "02", "ロゴ体系"), ("color", "03", "色トークン"),
       ("type", "04", "書体・余白・2 層 UI"), ("configurator", "05", "実寸 RF Configurator"), ("maximalism", "06", "万博 7 原則と吹き出し"),
       ("photo", "07", "写真 T1 / T2"), ("media", "08", "媒体 4 軸"), ("icons", "09", "アイコン 24 点"), ("docs", "10", "正本文書")]

GRID = '<rect width="{w}" height="{h}" fill="#38BDF8"/><rect width="{w}" height="{h}" fill="url(#bp)"/>'


def app_fig(w: int, h: int, label: str = "") -> str:
    """System UI(Dark)のミニチュア。1px 線・影なし、黄は実行ボタン・主電流・共振点・選択線だけ。"""
    x1, x2 = round(w * .22), round(w * .56)
    top, bot = round(h * .11), round(h * .94)
    s = min(x2 - x1, bot - top) - 24
    cx, cy = (x1 + x2 - s) // 2, (top + bot - s) // 2
    pl, pr, pt, pb = x2 + 24, w - 14, top + 16, bot - 18
    rows = "".join(f'<path d="M12 {y}H{round(x1 * .45)}" stroke="#94A3B8" stroke-width="3"/><path d="M{round(x1 * .6)} {y}H{x1 - 12}" stroke="#F8FAFC" stroke-width="3"/>' for y in range(top + 20, bot - 8, max(16, h // 15)))
    grid = "".join(f"M{pl} {round(pt + (pb - pt) * k / 4)}H{pr}M{round(pl + (pr - pl) * k / 4)} {pt}V{pb}" for k in range(5))
    m, d = (pl + pr) // 2, pb - pt
    dip = lambda a, b, c: f"M{pl} {pt + a}H{m - 34}C{m - 12} {pt + a} {m - 9} {pt + b} {m + c} {pt + b}C{m + 9} {pt + b} {m + 12} {pt + a} {m + 34} {pt + a}H{pr}"
    a11y = f'role="img" aria-label="{label}"' if label else 'aria-hidden="true"'
    return (f'<svg viewBox="0 0 {w} {h}" {a11y}><rect width="{w}" height="{h}" fill="#090E1A"/><rect y="{top}" width="{w}" height="{bot - top}" fill="#0F172A"/>'
            f'<svg x="12" y="{round(top * .5 - h * .025)}" width="{round(h * .05 * 763 / 166)}" height="{round(h * .05)}" viewBox="0 0 763 166" color="#F8FAFC"><use href="#wm"/></svg><rect x="{w - round(w * .1) - 12}" y="{round(top * .2)}" width="{round(w * .1)}" height="{round(top * .6)}" fill="#FACC15"/>'
            f'<path d="M0 {top}H{w}M0 {bot}H{w}M{x1} {top}V{bot}M{x2} {top}V{bot}" stroke="#334155" fill="none"/>{rows}<path d="M1 {top + 10}v20" stroke="#FACC15" stroke-width="2"/>'
            f'<svg x="{cx}" y="{cy}" width="{s}" height="{s}" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="patch" fill="#94A3B8"/><path d="M0 30H60V34H0Z" fill="#FACC15"/></svg>'
            f'<g fill="none"><path d="{grid}" stroke="#1E293B"/><path d="M{pl} {pt + round(d * .62)}H{pr}" stroke="#FACC15"/><path d="{dip(round(d * .1), round(d * .74), 3)}" stroke="#F8FAFC" stroke-width="1.5" stroke-dasharray="5 4"/><path d="M{pl} {pb - 6}H{m - 40}C{m - 16} {pb - 6} {m - 12} {pt + round(d * .42)} {m} {pt + round(d * .42)}C{m + 12} {pt + round(d * .42)} {m + 16} {pb - 6} {m + 40} {pb - 6}H{pr}" stroke="#34D399" stroke-width="1.5"/><path d="{dip(round(d * .06), round(d * .8), 0)}" stroke="#38BDF8" stroke-width="2"/></g>'
            f'<rect x="{m - 4}" y="{pt + round(d * .8) - 4}" width="8" height="8" fill="#FACC15"/></svg>')


PILLAR_FIGS = [
    f'<svg viewBox="0 0 560 240" aria-hidden="true">{GRID.format(w=560, h=240)}<path d="M-20 262L260 100V144L60 260Z" fill="url(#ht)" stroke="#0F172A" stroke-width="3"/><path d="M212 36H532V212H212Z" fill="#0F172A"/><path d="M204 28H524V204H204Z" fill="#fff" stroke="#0F172A" stroke-width="4"/><svg x="226" y="52" width="128" height="128" viewBox="0 0 64 64" shape-rendering="crispEdges"><rect width="64" height="64" fill="#0F172A"/><path data-topo="patch" fill="#FACC15"/></svg><svg x="376" y="60" width="124" height="27" viewBox="0 0 763 166" color="#0F172A"><use href="#wm"/></svg><path d="M376 128H500V172H376Z" fill="#FACC15" stroke="#0F172A" stroke-width="4"/></svg>',
    app_fig(560, 240),
]


def swarm(*bs) -> str:
    """重なり吹き出し(SVG)。各要素は (x, y, 文字, 色, しっぽ dl/dr/ul/ur, 文字サイズ)。後の要素ほど手前。"""
    out = ""
    for x, y, s, c, (v, side), z in bs:
        w, h = round(len(s) * z * .6 + z * 1.4), round(z * 1.9)
        a, b = (x + 8, x + 8 + z) if side == "l" else (x + w - 8, x + w - 8 - z)  # しっぽの鉛直辺と、反対側の根元
        ty, by = (y - z, y) if v == "u" else (y + h + z, y + h)
        tail = f"L{a} {by}L{a} {ty}L{b} {by}" if (side == "l") == (v == "u") else f"L{b} {by}L{a} {ty}L{a} {by}"
        p = f"M{x} {y}" + (tail if v == "u" else "") + f"H{x + w}V{y + h}" + (tail if v == "d" else "") + f"H{x}Z"
        out += f'<path class="s" d="{p}"/><path class="{c}" d="{p}"/>'
        if c in "kb":  # 墨どうしが重なっても輪郭が残るよう、内側に細枠
            out += f'<path class="i{c}" d="M{x + 3} {y + 3}h{w - 6}v{h - 6}h{6 - w}z"/>'
        out += f'<text class="t{c}" x="{x + w / 2:g}" y="{y + h / 2 + z * .35:.0f}" font-size="{z}">{s}</text>'
    return f'<g class="sw">{out}</g>'


DOTS = '<rect x="{x}" y="0" width="{w}" height="{h}" fill="url(#dt)"/>'
LAW_FIGS = [
    f'<svg viewBox="0 0 640 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{GRID.format(w=640, h=240)}<g stroke="#0F172A" stroke-width="4"><rect x="40" y="60" width="120" height="120" fill="#38BDF8"/><rect x="160" y="60" width="120" height="120" fill="#0F172A"/><rect x="280" y="60" width="120" height="120" fill="#fff"/><rect x="400" y="60" width="120" height="120" fill="#FACC15"/><path d="M536 76H600V164H536ZM536 164L600 76" fill="#38BDF8" stroke-dasharray="10 8"/></g></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true">{GRID.format(w=320, h=140)}<path d="M-20 152L340 -56V-12L-20 196Z" fill="#FACC15" stroke="#0F172A" stroke-width="4"/><path d="M40 20H120V100H40Z" fill="#fff" stroke="#0F172A" stroke-width="4"/><text x="80" y="66" font-size="18" text-anchor="middle" fill="#0F172A">0/90°</text><path d="M224 96H296V128H224Z" fill="#0F172A"/><text x="260" y="118" font-size="18" text-anchor="middle" fill="#FACC15">30°</text></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true"><rect width="320" height="140" fill="#38BDF8"/>{DOTS.format(x=0, w=320, h=140)}<path d="M80 32H256V124H80Z" fill="#0F172A"/><path d="M72 24H248V116H72Z" fill="#fff" stroke="#0F172A" stroke-width="4"/><path d="M90 42H230V98H90Z" fill="#FACC15" stroke="#0F172A" stroke-width="3"/><text x="160" y="76" font-size="18" text-anchor="middle" fill="#0F172A">16px 白縁</text></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true"><rect width="320" height="140" fill="#38BDF8"/>{DOTS.format(x=0, w=104, h=140)}<rect x="104" width="112" height="140" fill="#0F172A"/><svg x="112" y="22" width="96" height="96" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="bpf" fill="#FACC15"/></svg><rect x="216" width="104" height="140" fill="#fff"/><path d="M104 0V140M216 0V140" stroke="#0F172A" stroke-width="4"/><g font-size="18" text-anchor="middle"><path d="M28 54H76V86H28Z" fill="#fff" stroke="#0F172A" stroke-width="3"/><text x="52" y="76" fill="#0F172A">高</text><path d="M136 54H184V86H136Z" fill="#fff" stroke="#0F172A" stroke-width="3"/><text x="160" y="76" fill="#0F172A">中</text><text x="268" y="76" fill="#0F172A">低</text></g></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true">{GRID.format(w=320, h=140)}<path d="M-8 20H176V120H-8Z" fill="#0F172A"/><path d="M192 20H328V120H192Z" fill="#fff" stroke="#0F172A" stroke-width="4"/><path d="M96 52H264V92H96Z" fill="#FACC15" stroke="#fff" stroke-width="10"/><path d="M96 52H264V92H96Z" fill="#FACC15" stroke="#0F172A" stroke-width="4"/><text x="180" y="78" font-size="18" text-anchor="middle" fill="#0F172A">BREAKOUT</text></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true">{GRID.format(w=320, h=140)}<path d="M52 44L160 70L268 104" fill="none" stroke="#0F172A" stroke-width="4" stroke-dasharray="8 6"/><g stroke="#0F172A" stroke-width="4"><path d="M20 20H100V60H20Z" fill="#fff"/><path d="M116 36H212V104H116Z" fill="#FACC15"/><path d="M232 84H304V124H232Z" fill="#fff"/></g><g font-size="24" text-anchor="middle" fill="#0F172A"><text x="60" y="49">1</text><text x="164" y="79">2</text><text x="268" y="113">3</text></g></svg>',
    f'<svg viewBox="0 0 320 140" aria-hidden="true">{GRID.format(w=320, h=140)}{swarm((-20, 4, "REV.A", "k", "dr", 14), (24, -6, "5.80 GHz", "w", "dl", 14), (222, -8, "εr 3.66", "k", "dl", 14), (262, 8, "50Ω LOCK", "w", "dl", 14), (-14, 28, "DRC OK", "y", "dr", 14), (248, 34, "28.0 GHz", "y", "dl", 14), (-20, 94, "GERBER READY", "k", "ur", 14), (40, 114, "FIG. 01", "w", "ul", 14), (212, 112, "3D FDTD", "k", "ul", 14), (258, 92, "64×64 Cu", "w", "ul", 14))}<rect x="76" y="46" width="168" height="60" fill="#fff" stroke="#0F172A" stroke-width="4"/><svg x="110" y="65" width="100" height="22" viewBox="0 0 763 166" color="#0F172A"><use href="#wm"/></svg></svg>',
]


def plane(y, fill, extra="", lab=""):
    return (f'<g transform="translate(150 {y}) skewX(-35) scale(1 .6)"><rect width="280" height="130" fill="{fill}" stroke="#0F172A" stroke-width="4"/>{extra}</g>'
            f'<path d="M28 {y + 24}H76V{y + 56}H28Z" fill="#0F172A"/><text x="52" y="{y + 46}" font-size="18" text-anchor="middle" fill="#FACC15">{lab}</text>')


ZFIG = ('<svg viewBox="0 0 460 472" role="img" aria-label="L0 地から L4 抜きの 1 点まで、5 層の重なり">'
        + plane(372, "#38BDF8", "", "L0")
        + plane(284, "#38BDF8", '<rect width="280" height="130" fill="url(#bp)"/><path d="M0 0H280V16H0Z" fill="#0F172A"/>', "L1")
        + plane(196, "#38BDF8", '<path d="M0 130L225 0H280V28L104 130Z" fill="#FACC15" stroke="#0F172A" stroke-width="3"/><path d="M16 14H90V46H16ZM190 78H264V110H190Z" fill="#fff" stroke="#0F172A" stroke-width="3"/>', "L2")
        + plane(108, "#0F172A", '<svg x="82" y="7" width="116" height="116" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="patch" fill="#FACC15"/></svg>', "L3")
        + plane(20, "#FFFFFF", "", "L4")
        # ロゴは変形禁止なので、面の傾きには合わせず正対で置く
        + '<svg x="184" y="43" width="148" height="32" viewBox="0 0 763 166" color="#0F172A"><use href="#wm"/></svg>'
        + "</svg>")

PART_FIGS = [
    f'<svg viewBox="0 0 320 128" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{GRID.format(w=320, h=128)}<rect width="320" height="32" fill="#38BDF8"/><rect width="320" height="32" fill="url(#rl)"/><path d="M0 32H320M56 56V104M32 80H80" stroke="#0F172A" stroke-width="3"/><path d="M128 60H296V100H128Z" fill="#fff" stroke="#0F172A" stroke-width="3"/><text x="212" y="86" font-size="16" text-anchor="middle" fill="#0F172A">FIG. 01 / 1:1</text></svg>',
    f'<svg viewBox="0 0 320 128" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{GRID.format(w=320, h=128)}<path d="M-20 170L340 -38V22L-20 230Z" fill="url(#ht)" stroke="#0F172A" stroke-width="3"/><rect x="24" y="16" width="64" height="64" fill="#0F172A"/><svg x="28" y="20" width="56" height="56" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="array" fill="#FACC15"/></svg></svg>',
    f'<svg viewBox="0 0 320 128" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{GRID.format(w=320, h=128)}<g stroke="#0F172A" stroke-width="3"><path d="M64 44H256V56H64Z" fill="#FACC15"/><path d="M64 60H256V88H64Z" fill="#fff"/><path d="M64 92H256V104H64Z" fill="#0F172A"/><path d="M64 16V32M256 16V32M64 24H256" fill="none"/></g></svg>',
    '<svg viewBox="0 0 320 128" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><image data-ph="t1_trace" y="-56" width="320" height="240"/><path d="M0 92H320V128H0Z" fill="#0F172A"/><text x="16" y="116" font-size="16" fill="#fff">PCB REV.A  εr 3.66  50Ω</text></svg>',
    f'<svg viewBox="0 0 320 240" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{GRID.format(w=320, h=240)}{swarm((40, 20, "5.80 GHz", "y", "dr", 18), (172, 26, "REV.A", "k", "dl", 18), (34, 180, "SIM = REAL.", "y", "ur", 18), (168, 186, "DRC OK", "w", "ul", 18), (64, 54, "64×64 Cu", "w", "ur", 18), (196, 60, "28.0 GHz", "y", "dl", 18), (-24, 102, "S11 -28.4 dB", "y", "ur", 18), (96, 88, "50Ω LOCK", "w", "dl", 20), (20, 138, "3D FDTD", "k", "ur", 18), (136, 132, "εr 3.66", "k", "dr", 20))}</svg>',
]


def t(x, y, s, size=20, fill="#0F172A", cls="", anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}"{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{s}</text>'


def logo(x, y, w, col="#0F172A"):
    return f'<svg x="{x}" y="{y}" width="{w}" height="{w * 166 / 763:.1f}" viewBox="0 0 763 166" color="{col}"><use href="#wm"/></svg>'


def topo(x, y, s, kind="patch"):
    return (f'<rect x="{x}" y="{y}" width="{s}" height="{s}" fill="#0F172A" stroke="#0F172A" stroke-width="4"/>'
            f'<svg x="{x}" y="{y}" width="{s}" height="{s}" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="{kind}" fill="#FACC15"/></svg>')


CURVE = '<path d="M{a} {b}h{h}c20 0 24 20 32 {d}c8 -{e} 12 -{d} 32 -{d}h{h}" fill="none" stroke="#38BDF8" stroke-width="5"/>'


def curve(a, b, h, d):
    return (f'<path d="M{a} {b}h{h}c24 0 28 {d * .3:.0f} 36 {d}c8 -{d * .7:.0f} 12 -{d} 36 -{d}h{h}" fill="none" stroke="#38BDF8" stroke-width="4"/>'
            f'<rect x="{a + h + 29}" y="{b + d - 7}" width="14" height="14" fill="#FACC15"/>')


CARD = 'fill="#fff" stroke="#0F172A" stroke-width="4"'
MINIS = [
    # 軸 1: LP とスライド
    f'<svg viewBox="0 0 720 456" role="img" aria-label="LP とスライドのミニチュア">{GRID.format(w=720, h=456)}'
    f'<path d="M36 36H452V428H36Z" fill="#0F172A"/><path d="M28 28H444V420H28Z" {CARD}/>{logo(48, 46, 92)}<path d="M324 40H428V72H324Z" fill="#FACC15" stroke="#0F172A" stroke-width="3"/>{t(376, 62, "予約する", 16, cls="s", anchor="middle")}<path d="M28 84H444" stroke="#0F172A" stroke-width="4"/>'
    f'<svg x="30" y="86" width="412" height="184"><rect width="412" height="184" fill="#38BDF8"/><rect width="412" height="184" fill="url(#bp)"/></svg><path d="M44 104H260V252H44Z" {CARD}/>{t(60, 146, "条件を入れると、", 22, cls="s")}{t(60, 176, "数秒で S11 まで", 22, cls="s")}<path d="M60 200H196V236H60Z" fill="#FACC15" stroke="#0F172A" stroke-width="3"/>{t(128, 224, "技術デモ", 17, cls="s", anchor="middle")}{topo(286, 108, 136)}<path d="M28 270H444" stroke="#0F172A" stroke-width="4"/>'
    + "".join(f'<path d="M{x} 292H{x + 116}V396H{x}Z" {CARD}/><svg x="{x + 12}" y="304" width="32" height="32" color="#0F172A"><use href="#gn-icon-{n}"/></svg><path d="M{x + 12} 354H{x + 100}M{x + 12} 374H{x + 72}" stroke="#0F172A" stroke-width="5"/>' for x, n in ((48, "em-s11"), (178, "pcb-gerber"), (308, "pcb-verify")))
    + f'<path d="M484 108H704V232H484Z" fill="#0F172A"/><path d="M476 100H696V224H476Z" {CARD}/><rect x="478" y="102" width="216" height="118" fill="#38BDF8"/><rect x="478" y="102" width="216" height="118" fill="url(#bp)"/><path d="M500 126H640V176H500Z" fill="#38BDF8"/>{logo(508, 138, 124)}<path d="M500 186H588V208H500Z" fill="#0F172A"/>{t(544, 202, "16:9 表紙", 14, "#FACC15", "s", "middle")}{topo(652, 180, 32, "bpf")}'
    f'<path d="M484 268H704V392H484Z" fill="#0F172A"/><path d="M476 260H696V384H476Z" {CARD}/><path d="M476 260H696V274H476Z" fill="#0F172A"/>{t(492, 302, "1 枚に 1 主張", 18, cls="s")}<path d="M492 322H580M492 340H564M492 358H576" stroke="#0F172A" stroke-width="5"/><path d="M600 316H680V368H600Z" fill="#0F172A"/>{curve(606, 326, 0, 30)}</svg>',
    # 軸 2: コンソール(System UI Dark)
    app_fig(720, 456, "RF コンソール(System UI Dark)のミニチュア"),
    # 軸 3: ポスターと OGP
    f'<svg viewBox="0 0 720 456" role="img" aria-label="ポスターと OGP のミニチュア"><rect width="720" height="456" fill="#fff"/><path d="M36 28H316V444H36Z" fill="#0F172A"/><svg x="28" y="20" width="280" height="416" viewBox="0 0 280 416">{GRID.format(w=280, h=416)}<svg x="0" y="0" width="280" height="200" viewBox="0 0 280 200"><defs><clipPath id="mc1"><path d="M0 0H110L0 64Z"/></clipPath></defs><image data-ph="t1_trace" width="280" height="210" preserveAspectRatio="xMidYMid slice" clip-path="url(#mc1)"/></svg><path d="M-10 70L132 -12H170L-10 92Z" fill="url(#ht)" stroke="#0F172A" stroke-width="3"/>{swarm((196, 6, "εr 3.66", "k", "dr", 13), (222, 24, "5.80 GHz", "w", "dl", 13), (212, 44, "50Ω LOCK", "y", "dl", 13), (-30, 140, "64×64 Cu", "k", "dr", 13), (-14, 158, "REV.A", "w", "dr", 13), (218, 168, "2.5D MoM", "k", "dl", 13), (224, 188, "28.0 GHz", "y", "ul", 13), (214, 272, "GERBER READY", "w", "ul", 13), (236, 290, "SMA", "k", "ur", 13), (-34, 244, "S11 -28.4", "y", "ur", 13), (-20, 264, "DRC OK", "w", "ur", 15))}'
    f'<path d="M68 120H220V272H68Z" fill="#0F172A"/><path d="M60 112H212V264H60Z" {CARD}/>{topo(74, 126, 124)}<path d="M28 316H252V396H28Z" {CARD}/>{t(42, 350, "電磁界設計から", 25, cls="s")}{t(42, 382, "人間を排除する。", 25, cls="s")}<path d="M16 16H152V60H16Z" fill="#38BDF8"/>{logo(30, 26, 108)}</svg><path d="M28 20H308V436H28Z" fill="none" stroke="#0F172A" stroke-width="4"/>'
    f'<path d="M356 100H700V280H356Z" fill="#0F172A"/><svg x="348" y="92" width="344" height="180" viewBox="0 0 344 180">{GRID.format(w=344, h=180)}<path d="M236 190L344 128V160L292 190Z" fill="url(#ht)" stroke="#0F172A" stroke-width="3"/><path d="M12 12H196V76H12Z" fill="#38BDF8"/>{logo(28, 27, 152)}<path d="M20 92H204V160H20Z" {CARD}/>{t(34, 122, "ENTER", 22)}{t(34, 148, "RF WORLD.", 22)}{swarm((262, -6, "5.80 GHz", "w", "dl", 13), (300, 10, "εr 3.66", "k", "ul", 13), (284, 116, "REV.A", "k", "ul", 13), (214, 120, "DRC OK", "w", "ur", 13), (244, 132, "GERBER READY", "y", "ur", 13))}<path d="M228 20H324V116H228Z" fill="#fff" stroke="#0F172A" stroke-width="3"/>{topo(236, 28, 80)}</svg><path d="M348 92H692V272H348Z" fill="none" stroke="#0F172A" stroke-width="4"/>{t(348, 308, "OGP 1200×630", 18)}{t(348, 340, "左: 展示ポスター A1 / B1", 18, cls="s")}{t(348, 372, "数値は SAMPLE DATA", 18, cls="s")}</svg>',
    # 軸 4: 基板
    f'<svg viewBox="0 0 720 456" role="img" aria-label="実機基板と銘板のミニチュア">{GRID.format(w=720, h=456)}<path d="M52 44H492V428H52Z" fill="#fff" stroke="#0F172A" stroke-width="4"/><path d="M40 32H480V416H40Z" fill="#0F172A"/><path d="M52 44H468V404H52Z" fill="none" stroke="#fff" stroke-width="2"/><svg x="140" y="64" width="240" height="240" viewBox="0 0 64 64" shape-rendering="crispEdges"><path data-topo="patch" transform="rotate(-90 32 32)" fill="#FACC15"/></svg><path d="M252 304H268V384H252Z" fill="#FACC15"/><path d="M228 384H292V440H228Z" fill="#FACC15" stroke="#0F172A" stroke-width="4"/>'
    + "".join(f'<rect x="{x}" y="{y}" width="20" height="20" fill="#0F172A" stroke="#FACC15" stroke-width="5"/>' for x in (68, 432) for y in (60,))
    + f'{logo(64, 322, 148, "#fff")}{t(308, 340, "PCB REV.A", 18, "#fff")}{t(308, 366, "εr 3.66  50Ω", 18, "#fff")}{t(308, 392, "SAMPLE SPEC", 14, "#FACC15")}'
    f'<path d="M544 64H672V192H544Z" fill="#0F172A"/><path d="M536 56H664V184H536Z" fill="#0F172A" stroke="#fff" stroke-width="4"/><svg x="556" y="76" width="88" height="88" viewBox="0 0 256 256" color="#fff"><use href="#gm"/></svg>{t(600, 222, "チップ・ピン", 17, cls="s", anchor="middle")}'
    f'<path d="M520 268H696V384H520Z" fill="#0F172A"/><path d="M512 260H688V376H512Z" {CARD}/>{logo(532, 282, 136)}<path d="M532 334H644M532 352H612" stroke="#0F172A" stroke-width="5"/>{t(600, 416, "名刺", 17, cls="s", anchor="middle")}</svg>',
]


def split_bold(s: str) -> tuple[str, str]:
    """「**題**: 本文」を分ける。"""
    m = re.match(r"\*\*(.+?)\*\*\s*(?:[:：]\s*)?(.*)", s, re.S)
    if not m:
        raise SystemExit(f"「**題**: 本文」の形ではありません: {s[:40]}")
    return m[1], m[2]


def lab(key: str, title: str, width: int, sizes: list[int], mark: str) -> str:
    def seg(name, label, opts, cur):
        b = "".join(f'<button class="gn-tab" type="button" value="{v}" aria-pressed="{str(v == cur).lower()}">{x}</button>' for v, x in opts)
        return f'<div class="ctl"><span>{label}</span><div class="seg" role="group" aria-label="{title}の{label}" data-g="{name}">{b}</div></div>'
    return (f'<div class="lab" data-lab="{key}" data-w="{width}"><p class="scr-h"><span>{title}</span><span>brand/masters/</span></p>'
            f'<div class="lab-stage"><div class="clear">{mark}<i class="t"></i><i class="b"></i></div></div><div class="lab-ctl">'
            + seg("bg", "背景", [("white", "白"), ("sky", "水色"), ("ink", "墨")], "white")
            + seg("w", "実寸", [(s, f"{s}px") for s in sizes], width)
            + '<p class="lab-note" aria-live="polite"></p><div class="row"><button class="gn-btn gn-btn-sm gn-btn-secondary" type="button" data-clear aria-pressed="false">0.5× 余白を表示</button>'
              '<button class="gn-btn gn-btn-sm gn-btn-primary" type="button" data-svgcopy>SVG コピー</button><button class="gn-btn gn-btn-sm gn-btn-secondary" type="button" data-svgdl>SVG ダウンロード</button></div></div></div>')


def kebab(k: str) -> str:
    return re.sub(r"(?<!^)([A-Z])", r"-\1", k).lower()


def swatches(group: dict, names: dict) -> str:
    out = ""
    for k, v in group.items():
        hx, var = v["$value"], f"--gn-{kebab(k)}"
        if f"{var}: {hx}" not in CSS_TOKENS:
            raise SystemExit(f"tokens.css に {var}: {hx} がありません")
        out += (f'<div class="swt"><i style="background:{hx}"></i><div><b>{names[k]}</b>'
                f'<button class="cp" type="button" data-copy="{hx}"><span>{hx}</span><small>コピー</small></button>'
                f'<button class="cp" type="button" data-copy="var({var})"><span>{var}</span><small>コピー</small></button></div></div>')
    return out


def squeeze(css: str) -> str:
    """ページに埋め込む分だけ、注釈と字下げを落とす(配布する tokens.css はそのまま)。"""
    return re.sub(r"\n\s*", "\n", re.sub(r"/\*.*?\*/", "", css, flags=re.S)).strip()


def surfaces() -> str:
    """同じ HTML を 3 つの面に置いた RF パラメータ・インスペクタ。違うのは data-surface / data-theme だけ。"""
    l, r, t, b = 36, 332, 8, 84  # プロットの枠(viewBox 340×104)
    x, y = lambda f: l + (f - 5.2) / 1.2 * (r - l), lambda v: t - v / 40 * (b - t)
    curve = "M" + "L".join(f"{x(f):.1f} {y(-.5 - 21.1 / (1 + ((f - 5.8) / .075) ** 2)):.1f}" for f in (5.8 + .6 * u * abs(u) for u in (i / 24 for i in range(-24, 25))))  # 共振の近くほど細かく刻む
    svg = '<svg class="insp-plot" viewBox="0 0 340 104" role="img" aria-label="S11 の周波数特性。5.80 GHz で −21.6 dB（見本）">{}</svg>'
    plot = (f'<g id="insp-g" class="insp-g"><path class="gr" d="'
            + "".join(f"M{l} {y(v):g}H{r}" for v in (0, -10, -20, -30, -40)) + "".join(f"M{x(5.2 + k * .2):g} {t}V{b}" for k in range(7)) + '"/>'
            + "".join(f'<text x="{l - 8}" y="{y(v) + 4:g}" text-anchor="end">{str(v).replace("-", "−")}</text>' for v in (0, -20, -40))
            + "".join(f'<text x="{x(f):g}" y="100" text-anchor="{a}">{f:.2f}</text>' for f, a in ((5.2, "start"), (5.8, "middle"), (6.4, "end")))
            + f'<path class="tr tr-target" d="M{l} {y(-20):g}H{r}"/><path class="tr tr-s11" d="{curve}"/><rect class="mk" x="{x(5.8) - 3:g}" y="{y(-21.6) - 3:.1f}" width="6" height="6"/></g>')
    field = lambda n, v, u: f'<label class="insp-f"><span>{n}</span><span class="gn-num-field"><input value="{v}" inputmode="decimal" autocomplete="off"><span class="gn-num-unit">{u}</span></span></label>'
    row = lambda k, n, v, lim, key="": f'<tr{key}><th scope="row">{k}<small>{n}</small></th><td class="gn-num">{v}</td><td class="gn-num gn-lim">{lim}</td></tr>'
    body = ('<div class="gn-topbar"><span class="insp-id"><svg class="ic" aria-hidden="true"><use href="#gn-icon-em-patch"/></svg>PATCH_5G80 · REV.A</span><span class="insp-m">2.5D MoM</span></div>'
            '<p class="gn-pane-head"><span>条件</span></p><div class="insp-in">' + field("中心周波数", "5.80", "GHz") + field("比誘電率", "3.66", "εr") + '</div>'
            '<p class="gn-pane-head"><span>結果</span><span>SAMPLE DATA</span></p>{plot}'
            + '<div class="gn-table-wrap"><table class="gn-table"><thead><tr><th>項目</th><th class="gn-num">値</th><th class="gn-num">目標</th></tr></thead><tbody>'
            + row("S11", "反射", "−21.6 dB", "≤ −20.0", ' class="is-key"') + row("S21", "結合", "−17.0 dB", "≤ −15.0") + row("BW", "−10 dB 帯域", "166 MHz", "≥ 150") + '</tbody></table></div>'
            '<div class="insp-act"><button class="gn-btn gn-btn-run" type="button"><svg class="ic" aria-hidden="true"><use href="#gn-icon-app-play"/></svg>計算を実行</button><button class="gn-btn gn-btn-secondary" type="button">保存</button>'
            '<button class="gn-btn gn-btn-ghost" type="button">戻す</button><button class="gn-btn gn-btn-danger" type="button">削除</button></div>'
            '<div class="gn-statusbar"><span>READY 4.2 s</span><span style="margin-left:auto">Cu 18μm</span></div>')
    USE = '<use href="#insp-g"/>'  # 図は 1 度だけ書き、色は置いた面の変数を継ぐ
    return "".join(f'<figure><figcaption>{n}<code>{c}</code></figcaption><div class="gn-console insp" {a}>{body.replace("{plot}", svg.format(plot if c == "brand" else USE))}</div></figure>' for n, c, a in (
        ("Brand", "brand", 'data-surface="brand"'), ("System UI Light", "app", 'data-surface="app"'), ("System UI Dark", "app / dark", 'data-surface="app" data-theme="dark"')))


def tiers() -> str:
    """System UI のボタン階層。上ほど強い。"""
    play = '<svg class="ic" aria-hidden="true"><use href="#gn-icon-app-play"/></svg>'
    rows = (("run", play + "計算を実行", "ソルバの実行だけ。1 画面に 1 つ"), ("primary", "適用", "フォームの主操作"), ("secondary", "保存", "並びの操作"),
            ("ghost", "戻す <kbd>Ctrl Z</kbd>", "取り消しや補助。枠なし"), ("danger", "削除", "赤は文字と細い枠だけ"), ("danger", "削除する", "最終確認の画面（.gn-float）の中だけ塗る"))
    body = "".join(f'<div class="tier"><span{' class="gn-float"' if "削除する" in t else ""}><button class="gn-btn gn-btn-{k}" type="button">{t}</button></span><div><b>.gn-btn-{k}</b><p>{d}</p></div></div>' for k, t, d in rows)
    return "".join(f'<figure><figcaption>{n}</figcaption><div class="gn-console insp" {a}>{body}</div></figure>' for n, a in (
        ("System UI Light", 'data-surface="app"'), ("System UI Dark", 'data-surface="app" data-theme="dark"')))


def lum(h: str) -> float:
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c)
    return .2126 * r + .7152 * g + .0722 * b


def wcag() -> str:
    b = {k: v["$value"] for k, v in COL["brand"].items()}
    rows = ""
    for key, fg, bg, label in (("inkOnWhite", "ink", "white", "墨 × 白"), ("inkOnYellow", "ink", "yellow", "墨 × 黄"),
                               ("inkOnSky", "ink", "sky", "墨 × 水色"), ("whiteOnSky_FORBIDDEN", "white", "sky", "白 × 水色")):
        hi, lo = sorted((lum(b[fg]), lum(b[bg])), reverse=True)
        v = round((hi + .05) / (lo + .05), 1)
        assert v == COL["wcagContrast"][key], key
        ng = key.endswith("FORBIDDEN")
        rows += (f'<tr><td><span class="smp" style="color:{b[fg]};background:{b[bg]}">文字 Aa</span></td><th scope="row">{label}</th>'
                 f'<td class="gn-num" style="text-align:left">{v}:1</td><td><span class="{"ng" if ng else "ok"}">{"NG" if ng else "AAA"}</span></td></tr>')
    return ('<div class="gn-table-wrap"><table class="gn-table"><thead><tr><th>見本</th><th>文字 × 面</th><th>比</th><th>判定</th></tr></thead>'
            f"<tbody>{rows}</tbody></table></div>")


def doc_panel(i: int, name: str, text: str) -> str:
    n, b = len(text.splitlines()), len(text.encode())
    return (f'<div id="p-d{i}" role="tabpanel" aria-labelledby="t-d{i}"{" hidden" if i > 1 else ""}><div class="doc-bar"><p class="small"><code>{name}</code> {n} 行 / {b:,} バイト</p>'
            f'<div class="row"><button class="gn-btn gn-btn-sm gn-btn-primary" type="button" data-copy-doc="{name}">全文をコピー</button><button class="gn-btn gn-btn-sm gn-btn-secondary" type="button" data-dl-doc="{name}">Markdown をダウンロード</button></div></div>'
            f'<div class="viewer md" tabindex="0" role="region" aria-label="{name} の全文">{md(text)}</div></div>')


def main() -> None:
    s1, s2, s3, s4 = (sec(BRAND, f"{n}. ") for n in range(1, 5))
    b61, b62 = sec(BRAND, "6-1."), sec(BRAND, "6-2.")
    css, js = (SRC / "portal.css").read_text(), (SRC / "portal.js").read_text()
    for name, src in (("portal.css", css), ("portal.js", js), ("tokens.css", CSS_TOKENS)):
        for bad in ("linear-gradient(", "radial-gradient(", "conic-gradient(", "blur(", "#1d4ed8", "#1e40af", "https://fonts."):
            if bad in src.lower():
                raise SystemExit(f"{name}: 禁止表現 {bad}")

    core = [x[1:].strip() for x in sec(BRAND, "核命題").strip().split("\n")]
    pillars = [split_bold(x) for x in items(sec(BRAND, "ブランドの視覚コンセプト"))]
    laws = [split_bold(x) for x in items(sec(BRAND, "5-1."))]
    parts = items(sec(BRAND, "5-3."))
    media = tbl(sec(BRAND, "7. "))
    assert len(pillars) == 2 and len(laws) == 7 and len(parts) == 5 and len(media) == 5 and len(ICONS) == 24

    ratio = COL["areaRatio"]
    names = {"sky": "Sky Blue（主地）", "skyTint": "Sky Tint（補助）", "skyHover": "Sky Hover", "ink": "Deep Ink（墨）", "inkMuted": "Ink Muted（補助墨）",
             "white": "Pure White（白）", "surfaceSubtle": "Surface Subtle", "yellow": "Copper Yellow（黄）", "yellowHover": "Yellow Hover",
             "success": "成功", "warning": "警告", "danger": "エラー", "border": "枠線", "borderSubtle": "補助線"}
    cls = {"Heading": "heading", "Title": "title", "Body": "body", "Button-lg": "button-lg", "Button-md": "button-md", "Button-sm": "button-sm", "Caption": "caption"}
    scale = ""
    for n, v in TOK["typography"]["styles"].items():
        c = cls[n] if n in cls else f"{cls[n.split()[0]]}-{n.split()[1]}"
        assert f".{c} {{" in CSS_TOKENS, c
        mono = ' style="font-family:var(--gn-font-mono)"' if n.startswith("Button") else ""
        scale += f'<div class="ty"><p class="{c}"{mono}>{"電磁界設計" if n.startswith("Heading") else "条件を入れると、数秒で S11 を出力します"}</p><code>{n} / {v["size"]} / {"1.2" if n in ("Heading 1", "Heading 2", "Heading 3") else v["lineHeight"]} / {v["weight"]}</code></div>'

    short = ["B2B LP・Canva スライド", "RF コンソール UI", "展示ポスター・OGP", "実機 PCB・ハードウェア"]
    tabs = "".join(f'<button class="gn-tab" role="tab" id="t-m{i}" aria-controls="p-m{i}" aria-selected="{str(i == 1).lower()}">軸 {i}: {s}</button>' for i, s in enumerate(short, 1))
    panels = ""
    for i, r in enumerate(media[1:], 1):
        rows = "".join(f'<tr><th scope="row">{inline(h)}</th><td>{inline(c)}</td></tr>' for h, c in zip(media[0][1:], r[1:]))
        panels += (f'<div class="m4" id="p-m{i}" role="tabpanel" aria-labelledby="t-m{i}"{" hidden" if i > 1 else ""}><div class="mini">{MINIS[i - 1]}</div>'
                   f'<div class="gn-table-wrap"><table class="gn-table"><tbody>{rows}</tbody></table></div></div>')

    icon_svgs = {i["name"]: rd(f"brand/icons/{i['name']}.svg") for i in ICONS}
    tiles = "".join(f'<button class="tile" type="button" data-icon="{i["name"]}" data-cat="{i["category"]}" title="{esc(i["description"])}"><span class="tile-i"><svg aria-hidden="true"><use href="#gn-icon-{i["name"]}"/></svg></span>'
                    f'<span class="tile-t"><b>{i["jpLabel"]}</b><code>{i["name"]}</code><small>SVG をコピー</small></span></button>' for i in ICONS)

    data = {"docs": {"brand.md": BRAND, "DESIGN.md": DESIGN}, "sprite": SPRITE, "icons": icon_svgs,
            "logos": {"wm": {"svg": WM, "ratio": 763 / 166, "file": "geneon-wordmark"}, "gm": {"svg": GM, "ratio": 1, "file": "geneon-monogram-g"}}}
    photo_cmd = re.search(r"```bash\n(.*?)\n```", b62, re.S)[1]
    after_tbl = b62[b62.rindex("|\n") + 2:]
    fav = quote(re.sub(r"\s+", " ", rd("brand/generated/web-icons/geneon-monogram-g-ink-favicon.svg")))

    slots = {
        "VERSION": VERSION, "LOCKED": TOK["meta"]["lockedDate"], "FAVICON": f"data:image/svg+xml,{fav}", "FONTS": fonts(),
        "TOKENS_CSS": squeeze(CSS_TOKENS), "CSS": squeeze(css), "LOGO_SYMBOLS": SYMBOLS,
        "SPRITE_SYMBOLS": re.search(r"<svg[^>]*>(.*)</svg>", SPRITE, re.S)[1].strip(),
        "NAV": "".join(f'<a href="#{i}"><span>{n}</span>{x}</a>' for i, n, x in NAV),
        "CORE": "".join(f"<p>{inline(x.replace('**', '') if k == 0 else x)}</p>" for k, x in enumerate(core)),
        "PILLARS": "".join(f'<div class="pillar">{f}<div class="md"><h4>{inline(a)}</h4>{md(re.sub(r"(?m)^ +", "", b))}</div></div>' for f, (a, b) in zip(PILLAR_FIGS, pillars)),
        "VOICE_RULES": md("\n".join(x for x in sec(BRAND, "日本語のトーンとボイス").split("\n") if x.startswith("- "))),
        "VOICE_TABLE": table(tbl(s1), "say"),
        "LAB_WM": lab("wm", "Geneon ワードマーク", 180, [88, 120, 180, 260], '<svg class="mark" viewBox="0 0 763 166" role="img" aria-label="Geneon ワードマーク"><use href="#wm"/></svg>'),
        "LAB_G": lab("gm", "G モノグラム", 64, [16, 24, 32, 48, 64], '<svg class="mark" viewBox="0 0 256 256" role="img" aria-label="G モノグラム"><use href="#gm"/></svg>'),
        "LOGO_RULES": md(sec(BRAND, "ロゴ運用ルール")),
        "RATIO": "".join(f'<div class="bg-{k}" style="flex:{ratio[k][:-1]};background:{COL["brand"][k]["$value"]};color:{"#FFFFFF" if k == "ink" else "#0F172A"}"><b>{ratio[k]}</b>{n}</div>' for k, n in (("sky", "Sky"), ("ink", "Ink"), ("white", "White"), ("yellow", "Yellow"))),
        "SW_PRIM": swatches(COL["brand"], names), "SW_SEM": swatches(COL["semantic"], names), "WCAG": wcag(),
        "FORBIDDEN": md(sec(BRAND, "禁止配色")), "TYPE_RULES": md(s4[s4.rindex("|\n") + 2:]), "TYPE_SCALE": scale,
        "SURFACES": surfaces(), "TIERS": tiers(), "SURFACE_TABLE": table(tbl(sec(DESIGN, "2-1-B.")), "tk2"),
        "LADDER": "".join(f'<div><span>{v}</span><code>--gn-space-{k}</code><i style="width:{v}"></i></div>' for k, v in TOK["spacing"].items()),
        "LAWS": "".join(f'<article class="law">{f}<div><h4>{inline(a)}</h4><p>{inline(b)}</p></div></article>' for f, (a, b) in zip(LAW_FIGS, laws)),
        "ZFIG": ZFIG, "LAYERS": table(tbl(sec(BRAND, "5-2."))),
        "PARTS": "".join(f'<div class="part">{f}<div class="md">{md("- " + p)}</div></div>' for f, p in zip(PART_FIGS, parts)),
        "PH_RAW": photo("raw_trace.jpg", (260, 420, 1540, 1380), (480, 360)),
        "PH_T1T": photo("t1_trace.png", (260, 420, 1540, 1380), (640, 480), True),
        # 下端 y≈730 に UNCALIBRATED の刻印があるので、その手前 y=690 で切る(brand.md §6-2)
        "PH_T1S": photo("t1_scope.png", (700, 0, 1620, 690), (640, 480), True),
        "PH_T2": photo("t2_pcb.png", (100, 200, 1380, 1160), (640, 480), True),
        "PHOTO_CMD": esc(photo_cmd), "PHOTO_TABLE": table(tbl(b62)), "PHOTO_RULES": md(after_tbl), "EM_RULES": md(b61),
        "MEDIA_TABS": tabs, "MEDIA_PANELS": panels, "TILES": tiles,
        "DOC_PANELS": doc_panel(1, "brand.md", BRAND) + doc_panel(2, "DESIGN.md", DESIGN),
        "DATA": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"), "JS": js,
    }
    page = (SRC / "portal.html").read_text()
    # 雛形側の差し込み口だけを 1 回で置換する(正本本文の {{placeholder}} には触らない)
    used = set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", page))
    if used != set(slots):
        raise SystemExit(f"差し込み口の過不足: {used ^ set(slots)}")
    out = re.sub(r"\{\{([A-Z0-9_]+)\}\}", lambda m: slots[m[1]], page).encode()
    if len(out) >= MAX_BYTES:
        raise SystemExit(f"{len(out):,} バイト: 上限 {MAX_BYTES:,} を超えました")
    for p in ("brand/index.html", "docs/index.html"):
        (REPO / p).parent.mkdir(exist_ok=True)
        (REPO / p).write_bytes(out)
    print(f"portal: {len(out):,} bytes → brand/index.html = docs/index.html")
    for k in ("PH_RAW", "PH_T1T", "PH_T1S", "PH_T2"):
        print(f"  {k}: {len(slots[k]):,}")


if __name__ == "__main__":
    main()
