# Geneon Pure Vector Logo Masters (`brand/masters/`)

このディレクトリには、`Geneon` ブランドの **純ベクター原版 SVG 2 点** のみを保管する。配布用の多色展開・透過 PNG・favicon・アプリアイコンはすべてこの 2 点から生成し、`brand/generated/` へ格納する。

| ファイル | 役割 | `viewBox` | `svg_audit` | 主要構造パラメータ |
|---|---|---|---|---|
| `geneon-wordmark-master.svg` | 主ワードマーク `Geneon`（墨 `#0F172A`） | `0 0 800 240` | `100/100` (`0 FAIL / 0 WARN`) | Title Case `Geneon`、縦丸スタジアム曲線 `R63 / R28`、線幅 `G=35 / 小文字=31`、統一角 `+18.5°`（`G` と 2 つの `e`）、光学字間 `[22, 22, 23, 18, 22]`、中央余白 `L98.5 / R98.5 / T37.0 / B37.0`、`<text>` 0 件 |
| `geneon-monogram-g-master.svg` | 単体モノグラム `G`（墨 `#0F172A`） | `0 0 256 256` | `100/100` (`0 FAIL / 0 WARN`) | ワードマーク先頭 `G` と完全同一の造形。`16px` ファビコンまで潰れず判別可能。 |

## 編集禁止・差し替えルール
- 原版の頂点・カーニング・角度を個別案件（LP・スライド・ポスター）側で直接改変しない。
- 原版を更新する場合は必ず `svg_audit.py` で `100/100`（`0 FAIL / 0 WARN`）およびオーナー承認を得たうえで `brand/generated/` と `brand/index.html` を再生成する。
