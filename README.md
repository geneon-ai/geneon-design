# geneon-design

`geneon-design` は、Geneon のブランド規則（[`brand.md`](./brand.md)）、デザインシステム実装仕様（[`DESIGN.md`](./DESIGN.md)）、機械可読トークン（`tokens/`：Brand / System UI 2 層対応）、純ベクターロゴ原版と配布キット（`brand/masters/`・`brand/generated/`）、独自カスタムアイコン 24 点（`brand/icons/`）、Lean 4 違反チェッカー（`specs/design-spec-lean/`）、および単体動作するインタラクティブ・ブランドガイド（`brand/index.html` / GitHub Pages: https://geneon-ai.github.io/geneon-design/）を管理する唯一の正本（SSOT）リポジトリです。

## 3 リポジトリとの関係（一方向依存）

```text
geneon-design (SSOT・本リポ)
  ├──► geneon-web    (公開コーポレート・B2B LP)
  └──► geneon-studio (Private 制作スタジオ: Canva スライド・ポスター・動画)
         └── [昇格ゲート] 確定した再利用資産のみ geneon-design へ反映
```

本リポから `geneon-studio` や `geneon-web` を参照することはありません。

## ディレクトリ構成

| パス | 役割 |
|---|---|
| `brand.md` | ブランド核・日本語トーン・ロゴ・配色・万博 7 原則・T1/T2 写真処理・媒体 4 軸・独自アイコン 24 点の正本 |
| `DESIGN.md` | Brand / System UI 2 層トークン・命名書体・余白・`.gn-*` UI 部品・Canva 16:9 造形仕様・Do/Don't・機械検証仕様の正本 |
| `llms.txt` / `skills/` | AI エージェント向け要約索引と同梱知識スキル（`geneon-design-knowledge`） |
| `tokens/` | `tokens.json`（W3C DTCG）・`tokens.css`・`tailwind.theme.css`・`media-tokens.json`（スライド/動画/ポスター用） |
| `brand/masters/` | 純ベクター原版 SVG 2 点（`geneon-wordmark-master.svg`・`geneon-monogram-g-master.svg`、`svg_audit` 100/100） |
| `brand/generated/` | 配布ロゴ SVG 8 点、Canva 透過 PNG 15 点、Web アイコン 15 点、`manifest.json` |
| `brand/icons/` | `24×24` 整数グリッド独自カスタムアイコン 24 点（ブランド 18＋App 6）、`geneon-icons-sprite.svg`、`manifest.json` |
| `specs/design-spec-lean/` | Lean 4 形式仕様（WCAG 2.1 証明＋16 公理）＆任意リポジトリ違反チェッカー `check-geneon` |
| `brand/index.html` / `docs/index.html` | 外部依存ゼロ・オフライン単体動作するブランドガイドポータル（`brand/build_portal.py` で生成） |
| `assets/fonts/` / `assets/photos/` | SIL OFL 公式書体、T1/T2 焼き込み済み参照写真と `licenses.md` |
| `scripts/` | 実写焼き込み CLI（`prepare_brand_photo.py`）と自動検証器（`verify_design_system.py`） |

## よく使うコマンド

```sh
python3 scripts/verify_design_system.py --strict-full
scripts/check_repo.sh <対象リポジトリ>            # Lean 4 違反チェッカー（16公理・行番号＆修正案出力）
python3 scripts/prepare_brand_photo.py <input.jpg> --out-dir <out> --mode both --paper sky
python3 brand/build_icons.py && python3 brand/build_portal.py
```
