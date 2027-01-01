# `specs/design-spec-lean/` — Lean 4 形式仕様＆リポジトリ違反チェッカー（`check-geneon`）

Geneon Design System v1.0.0 の数理制約（WCAG 2.1 コントラスト比・13 段階余白ラダー・角丸 `0px` 規則）を Lean 4 カーネルで証明し（`sorry` / `admit` / `native_decide` 0 件）、任意のリポジトリを手元でスキャンしてデザインガイド違反を行番号・修正ヒント付きで検出するネイティブ実行バイナリ `check-geneon` です。

## 使い方（手元で任意のリポジトリを検査）

```sh
# 1. geneon-design の隣に置いた任意リポジトリ（geneon-web / geneon-studio / 自社アプリ等）を 1 コマンド検査
../geneon-design/scripts/check_repo.sh .

# 2. JSON 出力（CI・Git フック・AI エージェント連携用）
../geneon-design/scripts/check_repo.sh ../geneon-web --json

# 3. 自己テスト（Lean 4 証明済み WCAG 値＋意図的違反サンプルの検出確認）
../geneon-design/scripts/check_repo.sh --demo
```

終了コード: `0` = PASS（違反 0 件）、`1` = 違反あり、`2` = 入力/環境エラー。

## 検査する 16 公理（6 群）
- **Color / TokenSSOT**: `G1-COLOR-COBALT` / `G1-COLOR-PURPLE` / `G1-COLOR-GRADIENT` / `G1-TOKEN-DRIFT`
- **Geometry**: `G2-RADIUS-NONZERO` / `G2-SHADOW-BLUR` / `G2-BORDER-ONESIDED`
- **Typography & Competitor Separation**: `G3-FONT-SERIF` / `G3-FONT-SLOP` / `G3-FONT-ITALIC` / `G3-FONT-ULTRABOLD` / `G3-COMPETITOR-SMITH`
- **Photo & Logo Integrity**: `G4-PHOTO-CSSFAKE` / `G4-LOGO-TEXT`
- **Voice & Motion**: `G5-COPY-HYPE` / `G6-MOTION-DEFAULT`

ドキュメント内で禁止事項を解説する行、または `/* geneon-ignore: <理由> */` を明記した行は自動的に免除されます。
