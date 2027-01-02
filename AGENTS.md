# AGENTS.md (`geneon-design`)

## 役割（Single Source of Truth）
`geneon-design` は、Geneon の **ブランド規則・デザインシステム（Brand Surface / System UI Surface 2 層分離）・デザイントークン・ロゴ純ベクター原版・独自カスタムアイコン 24 点（ブランド 18 点＋App 操作 6 点）・Lean 4 違反チェッカー・公開ブランドガイドポータル** を管理する唯一の正本（SSOT）リポジトリである。

## 3 リポ境界と一方向依存（厳守）
- **上流 SSOT**: `geneon-web`（公開 LP）と `geneon-studio`（Canva スライド・ポスター・動画・グラフィック）およびプロダクト UI が本リポを一方向に参照する。
- **逆参照禁止**: 本リポから `geneon-studio` や `geneon-web` を絶対に参照しない。
- **昇格ゲート（Promotion Gate）**: `geneon-studio` で試作・検品して **確定した再利用資産（ロゴ原版・トークン・UI 部品・写真処理ルール）だけ** を本リポへ収録する。個別キャンペーンや一時的な試作ファイルは置かない。

## 文書と資産の役割
- **`brand.md`**: ブランド核・日本語トーン＆ボイス・ロゴ体系・配色＆WCAG・万博過剰積層 7 原則＋吹き出し群・T1/T2 写真処理・媒体 4 軸・独自アイコン 24 点規約。
- **`DESIGN.md`**: 3 層トークン・命名テキストスタイル・余白ラダー・コンポーネントクラス（`.gn-*`）・Canva 16:9 造形仕様・Do/Don't 失格基準・機械検証。
- **`llms.txt` / `skills/geneon-design-knowledge/SKILL.md`**: AI エージェント向け索引と知識スキル。
- **`tokens/`**: `tokens.json`・`tokens.css`・`tailwind.theme.css`・`media-tokens.json`。
- **`brand/`**: `masters/`（純ベクター原版）・`generated/`（配布 SVG/PNG/web-icons）・`icons/`（独自アイコン 24 点＋スプライト）・`index.html`（単体動作ブランドガイド、GitHub Pages 公開用 `docs/index.html` と完全同期）。
- **`specs/design-spec-lean/`**: Lean 4 形式仕様（WCAG 2.1 カーネル証明＋16 公理）＆任意リポジトリ違反チェッカー `check-geneon`（`scripts/check_repo.sh`）。

## 制作・変更時の厳守事項
1. **文章と造形の分担**: 日本語のブランド指針・コピー規約（`brand.md`・`DESIGN.md`・`llms.txt`・`SKILL.md`）は Gemini が正本管理する。ポータルビルドは `brand.md` と `DESIGN.md` を自動読み込みする。
2. **禁止事項**: スミスチャート禁止・Serif 体禁止（競合 ArenaPhysica 回避）、`[G] Geneon` 二重表記禁止、水色 `#72B8D8` 上の白文字/白ロゴ禁止、濃いコバルト禁止、グラデーション禁止、ぼかし影禁止、角丸カード禁止（OS アプリアイコンのスクワークルのみ例外）。
3. **検証**: 変更後は必ず `python3 scripts/verify_design_system.py --strict-full` を通す。
4. **Git 操作**: オーナーの明示承認なしに `git commit`・`git push`・公開リポ作成を行わない。
