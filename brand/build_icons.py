#!/usr/bin/env python3
"""Geneon 独自アイコン 24 点(ブランド 18 + App 操作 6)の決定論的ジェネレータ（brand.md §8）。

出力: brand/icons/<name>.svg ×24 / geneon-icons-sprite.svg / manifest.json
線は 0°/90° か ロゴ固有角 18.5°（傾き 1:3）だけ。check() が全線分を検査し、外れたら止まる。
App 操作の斜めは、64×64 銅箔と同じ 3px 升を重ねた段で表す。
"""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "brand/icons"
VERSION = json.loads((REPO / "tokens/tokens.json").read_text())["meta"]["version"]

CATEGORIES = {"em": "EM・ソルバ", "pcb": "基板・出力", "ui": "B2B・操作", "app": "App 操作"}
ATTRS = ('fill="none" stroke="currentColor" stroke-width="2" '
         'stroke-linecap="square" stroke-linejoin="miter"')

# name: (日本語名, 英語名, 説明, 線のパス, 塗りのパス)
ICONS = {
    "em-patch": ("パッチアンテナ", "Patch antenna", "角を 18.5° で落とした矩形パッチの輪郭と、切り込みへ入る給電線、給電ポート。",
                 "M11 8H7V3H15L21 5V21H7V16H11M3 12H14M3 9V15", ""),
    "em-meander": ("メアンダ線路", "Meander line", "折り返しを +18.5° で尖らせた遅延線路。",
                   "M3 20V6L9 4V20L15 18V6L21 4V20", ""),
    "em-s11": ("S11 共振", "S11 resonance", "直交軸の上の鋭い共振ディップと基準線。",
               "M3 3V21H21M7 6H10L13 15L16 6H21M7 12H8M18 12H21", ""),
    "em-wave": ("電磁波の伝播", "Wave propagation", "線状の波源から段階的に進む、量子化した波面。",
                 "M3 3V21M9 3V8H12V16H9V21M17 3V8H20V16H17V21", ""),
    "em-grid64": ("64×64 銅箔トポロジ", "64×64 copper grid", "バイナリ銅箔を縮約した非対称ピクセル格子。",
                  "M3 3H21V21H3Z", "M5 5H9V9H5ZM10 5H14V9H10ZM10 10H14V14H10ZM15 10H19V14H15ZM5 15H9V19H5Z"),
    "em-port50": ("50Ω 給電ポート", "50Ω port", "同軸の外導体と芯線、外へ出る給電線。",
                  "M15 8V5H3V19H15V16M10 12H21M21 8V16", "M6 9H12V15H6Z"),
    "pcb-gerber": ("ガーバー出力", "Gerber file", "右上を 18.5° で落とした製図シートと、表題欄、配線パターン。",
                 "M4 3H11L20 6V21H4ZM20 17H13V21M8 17V12H12V9H16", ""),
    "pcb-via": ("貫通ビア配列", "Via array", "配線の両側に並ぶ、角ランドの貫通ビア。",
                "M3 3H7V7H3ZM10 3H14V7H10ZM17 3H21V7H17ZM3 17H7V21H3ZM10 17H14V21H10ZM17 17H21V21H17ZM5 12H19", ""),
    "pcb-layer": ("3 層スタック", "3-layer stack", "銅箔・誘電体・地板の 3 層を、18.5° の斜め投影で重ねて表す。",
                 "M3 12L12 15L21 12M3 17L12 20L21 17", "M2 7.333L12 4L22 7.333L12 10.667Z"),
    "pcb-silk": ("シルク印刷", "Silkscreen mark", "レジストレーション十字と部品枠、1 番ピン印。",
                 "M3 7V3H7M17 3H21V7M7 21H3V17M12 7V17M7 12H17", "M17 17H22V22H17Z"),
    "pcb-sma": ("SMA コネクタ", "SMA edge connector", "基板端のフランジ、胴、中心ピン。",
                "M8 3H12V21H8ZM12 7H21V8M12 17H21V16M3 12H8M16 12H21", ""),
    "pcb-verify": ("実測一致", "Measured match", "計測波形の枠と、長辺が +18.5° のチェック。",
                 "M11 3H3V21H21V12M7 17H9V14H13V17H17M9 9L15 11L17.667 3", ""),
    "ui-generate": ("逆設計の自動生成", "Generate", "核のピクセルから直交方向へ放射する、先端 18.5° のスパーク。",
                 "", "M12 2L14.5 9.5L22 12L14.5 14.5L12 22L9.5 14.5L2 12L9.5 9.5ZM11 11V13H13V11ZM17 4H20V7H17ZM4 17H7V20H4ZM17 17H20V20H17Z"),
    "ui-speed": ("高速収束", "Fast convergence", "段差を上がって抜ける、先端 18.5° の前進ベクトル。",
                 "M3 20H5V13H9V6H14M13 13H18M9 20H13", "M13 3L22 6L13 9Z"),
    "ui-spec": ("仕様ロック", "Spec lock", "固定パラメータの枠とロックピン。",
                "M21 7V3H3V21H8M7 8H16M7 13H9M14 15V11H20V15", "M12 15H22V22H12ZM16 17V20H18V17Z"),
    "ui-export": ("書き出し", "Export", "枠の外へ抜ける、先端 18.5° の出力矢印。",
                  "M7 11H3V21H21V11H17M12 11V16", "M12 2L15.333 12H8.667Z"),
    "ui-cli": ("CLI 実行", "Run in CLI", "角張った端末枠とプロンプト記号。",
               "M3 4H21V20H3ZM7 8L14.5 10.5L7 13M14 16H17", ""),
    "ui-demo": ("技術デモ予約", "Book a demo", "日程グリッドと、選んだ時間枠。",
                "M3 5H21V21H3ZM3 10H21M8 3V5M16 3V5", "M12 13H18V18H12ZM6 13H9V15H6ZM6 16H9V18H6Z"),
    "app-copy": ("コピー", "Copy", "前後に重なる 2 枚のシート。", "M9 9H21V21H9ZM15 5V3H3V15H5", ""),
    "app-download": ("ダウンロード", "Download", "受け皿へ降りる、先端 18.5° の矢印。",
                     "M3 15V21H21V15M12 3V8", "M12 18L8.667 8H15.333Z"),
    "app-close": ("閉じる", "Close", "3px 升の段で組んだ X。", "",
                  "".join(f"M{x} {y}H{x + 3}V{y + 3}H{x}Z" for i in range(8) for x, y in ((4 + 2 * i, 4 + 2 * i), (4 + 2 * i, 18 - 2 * i)))),
    "app-search": ("検索", "Search", "直角のレンズと、段で下がる柄。", "M3 3H15V15H3Z", "M15 15H18V18H15ZM17 17H20V20H17ZM19 19H22V22H19Z"),
    "app-settings": ("設定", "Settings", "3 本の調整つまみ。",
                     "M3 5H13M19 5H21M3 12H5M11 12H21M3 19H13M19 19H21M13 3H19V7H13ZM5 10H11V14H5ZM13 17H19V21H13Z", ""),
    "app-play": ("実行・再生", "Run / play", "段で右へ狭まる再生記号。", "M5 3H8V5H11V7H14V9H17V11H20V13H17V15H14V17H11V19H8V21H5Z", ""),
}


def check(name: str, d: str) -> None:
    """絶対座標 M/H/V/L/Z だけを許し、線分の角度と枠内(2–22)を確かめる。"""
    x = y = sx = sy = 0.0
    for cmd, arg in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        n = [float(v) for v in arg.split()]
        px, py = x, y
        if cmd in "ML":
            x, y = n
        elif cmd == "H":
            x = n[0]
        elif cmd == "V":
            y = n[0]
        elif cmd == "Z":
            x, y = sx, sy
        else:
            raise SystemExit(f"{name}: 使えないコマンド {cmd}")
        if cmd == "M":
            sx, sy = x, y
        dx, dy = abs(x - px), abs(y - py)
        lo, hi = sorted((dx, dy))
        if cmd in "LZ" and lo and abs(hi / lo - 3) > 0.01:
            raise SystemExit(f"{name}: 角度違反 ({px},{py})→({x},{y})")
        if not (2 <= x <= 22 and 2 <= y <= 22):
            raise SystemExit(f"{name}: 余白 2px を越えた ({x},{y})")


def body(stroke: str, fill: str, rule: str) -> str:
    out = f'<path d="{stroke}"/>' if stroke else ""
    if fill:
        out += f'<path d="{fill}" fill="currentColor" fill-rule="{rule}" stroke="none"/>'
    return out


def main() -> None:
    assert len(ICONS) == 24
    OUT.mkdir(parents=True, exist_ok=True)
    symbols, meta = [], []
    for name, (jp, en, desc, stroke, fill) in ICONS.items():
        check(name, stroke)
        check(name, fill)
        inner = body(stroke, fill, "nonzero" if name.startswith("app-") else "evenodd")  # app の升は重なる
        (OUT / f"{name}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" {ATTRS}><title>{jp}</title>{inner}</svg>\n')
        symbols.append(f'<symbol id="gn-icon-{name}" viewBox="0 0 24 24" {ATTRS}>{inner}</symbol>')
        cat = name.split("-")[0]
        meta.append({"name": name, "category": cat, "categoryLabel": CATEGORIES[cat],
                     "jpLabel": jp, "enLabel": en, "description": desc})
    (OUT / "geneon-icons-sprite.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg">\n' + "\n".join(symbols) + "\n</svg>\n")
    (OUT / "manifest.json").write_text(json.dumps(
        {"version": VERSION, "grid": 24, "strokeWidth": 2, "icons": meta}, ensure_ascii=False, indent=2) + "\n")
    print(f"icons: {len(meta)} SVG + sprite + manifest → {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
