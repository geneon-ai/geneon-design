# Geneon Design System v1.2.0 実装仕様書（`DESIGN.md`）

- **Version**: `1.2.0`（2027-01-02 LP 準拠・彩度抑制ブループリント＆2px 精密枠・認知負荷削減ロック）
- **ブランド規則正本**: [`brand.md`](./brand.md)
- **AI 向け同梱リファレンス**: [`llms.txt`](./llms.txt) / [`skills/geneon-design-knowledge/SKILL.md`](./skills/geneon-design-knowledge/SKILL.md)
- **インタラクティブ・ブランドガイド**: [`brand/index.html`](./brand/index.html)（GitHub Pages 公開用: [`docs/index.html`](./docs/index.html)）

本書は、Web（`geneon-web`）・制作スタジオ（`geneon-studio`）・プロダクト UI の実装者が迷わず同一の品質と造形を再現するための **トークン・UI コンポーネント・スライド・機械検証の実装仕様正本** である。

---

## 1. 配布物と検証コマンド

```sh
# 1. 全正本・WCAG・SVG 100/100・24 アイコン・禁止表現の自動検証
python3 scripts/verify_design_system.py --strict-full

# 2. Lean 4 形式チェッカー（任意リポジトリの 16 公理違反を行番号付きで検出）
scripts/check_repo.sh <対象リポジトリ>

# 2. 実写写真の T1 / T2 焼き込み（生カラー直貼り・CSS filter 禁止）
python3 scripts/prepare_brand_photo.py <input.jpg> --out-dir <out> --mode both --paper sky

# 3. ブランドガイドポータルの決定論的再生成（brand.md / DESIGN.md / tokens / icons 同期）
python3 brand/build_portal.py
```

### 配布トークン 4 ファイル（`tokens/`）
| ファイル | 役割 | 主な参照元 |
|---|---|---|
| `tokens/tokens.json` | W3C DTCG 形式の 3 層トークン正本（Primitive / Semantic / Component） | 全ビルド・検証の単一ソース |
| `tokens/tokens.css` | CSS カスタムプロパティ（`--gn-*`）＋コンポーネントクラス層（`.gn-*`）＋命名タイポクラス | `geneon-web`・ブランドポータル・SaaS UI |
| `tokens/tailwind.theme.css` | Tailwind v4 `@theme` トークン定義 | `geneon-web`・React/Next/Vite 実装 |
| `tokens/media-tokens.json` | Canva `.pptx`（16:9）・ポスター・動画スクリプト向けの平坦化 JSON トークン | `geneon-studio`（`slides/`・`graphics/`・`videos/`） |

---

## 2. 3 層トークン体系（色・タイポ・余白・角丸・枠線・影・モーション）

### 2-1. 命名テキストスタイル（Tailwind スケール厳守・任意 px 禁止）
`IBM Plex Sans JP`（主）・`LINE Seed JP`（短尺見出し）・`IBM Plex Mono`（RF 数値・ボタン・CLI）の 3 書体のみ。**Serif 体・Italic・`900` ウェイト・汎用既定書体（Inter / Roboto / Arial / Helvetica）は禁止**。

| スタイル名 | Scale | Size / Line-Height | Weight | Tracking | 用途 |
|---|---|---|---|---|---|
| `Heading 1` | `6xl` | `60px / 60px` | `700` | `-0.02em` | ヒーロー主見出し |
| `Heading 2` | `5xl` | `48px / 48px` | `700` | `-0.02em` | セクション大見出し |
| `Heading 3` | `4xl` | `36px / 40px` | `700` | `-0.015em` | 機能ブロック見出し |
| `Heading 4` | `3xl` | `30px / 36px` | `700` | `-0.01em` | サブ見出し・スライド主見出し |
| `Heading 5` | `2xl` | `24px / 32px` | `700` | `-0.01em` | カード見出し |
| `Heading 6` | `xl` | `20px / 28px` | `600` | `0em` | 小見出し・パネル見出し |
| `Title 1 / 2 / 3` | `xl / lg / base` | `20/28`, `18/28`, `16/24` | `500` | `0em` | リード・強調サブタイトル |
| `Body 1 / 2 / 3` | `base` | `16px / 24px` | `600 / 500 / 400` | `0em` | 本文 |
| `Body 4 / 5 / 6` | `sm` | `14px / 20px` | `600 / 500 / 400` | `0em` | 補助本文・表セル |
| `Button-lg / md / sm` | `lg / base / sm` | `18/28`, `16/24`, `14/20` | `700` | `0.04em` | Mono 操作ボタン |
| `Caption 1 / 2 / 3` | `sm / xs / xs` | `14/20`, `12/16`, `12/16` | `500 / 600 / 400` | `0.02–0.08em` | 図面注記・スタンプ札 |

- 見出しは `text-wrap: balance`、本文は `text-wrap: pretty`。**日本語 2 行大見出し（Heading 1–3）には行間詰まり防止のため `line-height: 1.15–1.2`（モバイル `390px` では Heading 1/2=`30px`・カード見出し=`24px`）を適用する**。等幅トークン `--gn-font-mono` には和文フォールバックとして `IBM Plex Sans JP` を末尾指定する。RF 数値・周波数・KPI・入力欄・表・CLI・吹き出しの数字には必ず `font-variant-numeric: tabular-nums` を指定する。

### 2-1-B. 2 層 Surface トークン分離（Brand Surface vs System UI Surface）
LP・ポスター・Canva・動画のネオブルータリズム装飾を、毎日 8 時間使う RF 設計ツールへそのまま持ち込むと視線ノイズ過多（スロップ）になる。`tokens/tokens.css` は **5 つの共通 DNA（`0px` 直交角・同一書体・ぼかし影ゼロ・4 色アンカー・`+18.5°` 造形）** を共有しつつ、`[data-surface="brand"]` と `[data-surface="app"]`（Light / **Dark 標準推奨**）を厳格に分離する。

| 設計軸 | Brand Surface（`[data-surface="brand"]`） | System UI — Light（`[data-surface="app"]`） | System UI — Dark（`[data-surface="app"][data-theme="dark"]` 推奨） |
|---|---|---|---|
| **背景（Chrome / Panel）** | Sky `#72B8D8` / White `#FFFFFF` | Chrome `#F1F5F9` / Panel `#FFFFFF` / Subtle `#F8FAFC` | Chrome `#090E1A` / Panel `#0F172A` / Elevated `#162033` |
| **文字（Primary / Muted）** | `#0F172A` / `#334155` | `#0F172A` / `#475569` / Dim `#64748B` | `#F8FAFC` / `#94A3B8` / Dim `#64748B` |
| **角丸（Radius）** | `0px`（厳守） | **`0px`（厳守）** | **`0px`（厳守）** |
| **枠線（3 段階階層）** | 全周 `2px solid #0F172A`（精密枠） | Subtle `1px #E2E8F0` / Default `1px #CBD5E1` / Strong `1px #0F172A` | Subtle `1px #1E293B` / Default `1px #334155` / Strong `1px #94A3B8` |
| **影（Shadow）** | `3/4/6px 0 #0F172A`（軽ハード影・常設） | **インライン `none`**（浮遊層のみ `4px 4px 0 rgba(15,23,42,0.14)`） | **インライン `none`**（浮遊層のみ `4px 4px 0 rgba(0,0,0,0.45)`） |
| **色面積・黄の役割** | Sky 36% / Ink 32% / White 20% / Yellow 12% | Neutral 92% / Sky 5% / Yellow **≤ 3%**（主実行 CTA・銅箔/共振・2px 選択線のみ） | 同左 |
| **密度（Bar / Control / Row）** | Nav `64px` / Btn `44–48px` / Row `48px` | Topbar `44px` / Status `24px` / Control `32px`（密 `28px`）/ Row `32px` | 同左 |
| **モーション** | `220ms / 320ms / 600ms`（CTA 反発可） | **`100ms`**（状態切替）/ `180ms`（開閉）、**ホバー移動 (`translate`) 全面禁止** | 同左 |
| **プロット多系列色** | 4 色ロック | `S11 #0284C7` / `Target #CA8A04` / `S21 #059669` / `Meas #0F172A (dashed)` / `Limit #DC2626` | `S11 #72B8D8` / `Cu/Res #E2B535` / `S21 #34D399` / `Meas #F8FAFC (dashed)` / `Limit #F87171` |

### 2-2. 余白ラダー（厳守）
以下の 13 段階以外の任意ピクセル値を禁止する（`--gn-space-*`）：
`0` / `2` / `4` / `8` / `12` / `16` / `24` / `32` / `40` / `48` / `64` / `80` / `96px`

### 2-3. 角丸・枠線・ハード影
- **角丸（Radius）**: すべての UI 要素・カード・ボタン・入力欄・吹き出し・スライド枠は **`border-radius: 0px`** 徹底。唯一の例外は OS アプリアイコンのスクワークル（`22%`）。
- **枠線（Borders）**: Brand 層は全周 **`2px solid #0F172A`**（認知負荷を抑えた精密製図枠）。App 層は 3 段階 `1px` 枠。カードの片側だけに太帯を貼る `border-left` 色帯スロップ（`4–8px`）は禁止（例外: App 層テーブルの選択行インジケータ `2px` 左レールのみ許可）。
- **影（Shadows）**: ぼかし半径 `0px` の軽黒ベタオフセット影のみ許可（`3px 3px 0 #0F172A` / `4px 4px 0 #0F172A` / `6px 6px 0 #0F172A` / 暗面上は `4px 4px 0 #E2B535`）。`blur > 0` の影は全面禁止。

### 2-4. モーション規約
- イージング: 加重減速 **`cubic-bezier(0.22, 1, 0.36, 1)`** 固定（`ease` / `linear` 禁止）。
- 所要時間: Fast `220ms` / Base `320ms` / Reveal `600ms`。
- 対象プロパティ: **`transform` と `opacity` のみ**（レイアウト再計算を起こすプロパティ禁止）。
- `@media (prefers-reduced-motion: reduce)` で即座に動きを停止・縮退させる。

---

## 3. UI コンポーネント層（`tokens/tokens.css`・`.gn-*` クラス）

すべての Web 操作要素は **Hover / Active / Focus（`3px solid #0F172A`＋`#E2B535` 外縁等の明確なリング）/ Loading（0px 硬質スケルトン）/ Empty / Error（インライン墨枠赤表示）** の 6 状態を必ず備える。

| コンポーネント | クラス / トークン | 仕様 |
|---|---|---|
| **ナビゲーション（LP 推奨 / 文書用）** | `.gn-nav-dock` / `.gn-nav` | **LP 推奨（`.gn-nav-dock`）**: 画面下部中央に固定する墨 `#0F172A` 単一面モーフィングドック（`0px` 角・閉 `340px`→開 `496px`・幅→高さ→リンク順次展開・ホバー時他リンク 32% 減光＋黄ダッシュ `—`）。ドキュメント向けには上部 `64px` `.gn-nav`（下端 `2px` 墨線）も併用可。いずれも `Geneon` 単体ワードマークのみ。 |
| **ボタン・操作系（Brand 層）** | `.gn-btn`（`.gn-btn-primary` / `.gn-btn-secondary` / `.gn-btn-ink`） | Brand 層（LP・ポータル等）の操作ボタン（最小 `44–48px`・`2px` 墨枠・軽ハード影（`3px`））。※**System UI 層（App 向けボタン・入力・表・ワークベンチ部品）は v2.0 として実プロダクト設計時に `ui-research` からゼロ設計して追加予定**（色・寸法変数のみ先行保持）。 |
| **製図背景** | `.gn-blueprint` | `#72B8D8` 抑彩度ブループリント地＋純 SVG パターン 2 段方眼（`20px` `#FFFFFF` 22% / `80px` `#FFFFFF` 44% `1.5px`）。CSS `linear-gradient` を使わない。 |
| **絶縁フレーム・カード** | `.gn-frame` / `.gn-island` / `.gn-insulate` / `.gn-kpi` / `.gn-pair` | 白絶縁縁（`12–16px`）＋全周 `2px` 精密墨枠＋軽ハード影。 |
| **データ表** | `.gn-table` | 見出し行は墨地 `#0F172A` × 黄字 `#E2B535`、強調行は黄地 `#E2B535` × 墨字 `#0F172A`、`tabular-nums` 必須。根拠未実測の例示値には必ず `SAMPLE DATA` を明記する。 |
| **タブ・アラート・CLI** | `.gn-tabs` / `.gn-alert` / `.gn-code` | 選択タブは墨地×黄字。CLI は墨地 `#0F172A` × 白字（キーワード黄・文字列水色）。 |
| **建築吹き出し群** | `.gn-bubble` / `.gn-swarm` | `0px` 角＋`2px` 精密墨枠＋`30°/45°` 鋭角三角しっぽ（下向き・上向き `.gn-bubble-up` / `.is-up` 混在）＋軽ハード影（`3/4/6px`）。ポスターでは多層 `z-index` 重ね合わせ、LP では控えめな四隅アクセント配置（`opacity: .92`・`1199px` 以下非表示）を採る。 |

---

## 4. Canva 16:9 スライド造形仕様（`geneon-studio/slides/` 共通規則）

Canva インポート用ネイティブ編集可能 `.pptx` およびプレゼン資料は `tokens/media-tokens.json` を直接読み込んで生成し、以下を遵守する：
- **キャンバス**: `16:9`（`1920×1080px` / `13.333×7.5 in`）、安全マージン周囲 **`80px`**、基準グリッド **`40px`**。
- **書体**: `IBM Plex Sans JP`＋`IBM Plex Mono`（Canva 互換フォールバックは `Noto Sans JP Bold`）。セリフ・斜体禁止。
- **ロゴ配置**: 透過 PNG（`brand/generated/png/`）を縦横比固定で配置。表紙・中表紙・本文とも `Geneon` 単体のみ（`G Geneon` 禁止）。
- **密度切替**: 表紙・中表紙は抑彩度水色 `#72B8D8` 全面ブループリント（装飾密度 `60–80%`）、本文スライドは白地 `#FFFFFF`＋上端ルーラー帯＋`0px` `2px` 精密墨枠＆軽ハード影（装飾密度 `20–30%`）。
- **1 スライド 1 主張**: 過剰な箇条書き詰め込みや丸四角シャドウカード乱立を禁止。未確定の顧客数値・ロゴ・実績は捏造せず `{{placeholder}}` または `SAMPLE DATA` として明示する。

---

## 5. Do / Don't 禁止チェックリスト（P0 失格基準）

| 項目 | Do（合格） | Don't（P0 失格） |
|---|---|---|
| **ロゴ** | テキスト可能面は `Geneon` 単体、正方形極小枠だけ `G` 単体 | `[G] Geneon` 横並び、水色地上の白ロゴ、縦横比歪み、`<text>` 残存 SVG |
| **配色・影** | 4 色ベタ塗り（`#72B8D8/#0F172A/#FFFFFF/#E2B535`）＋`0px` 角＋全周 `2px` 精密墨枠＋軽ハード影 | 濃いコバルト `#1D4ED8/#1E40AF`、紫グラデ、ぼかし影、角丸カード、片側 `border-left` 色帯 |
| **競合分離** | 64×64 銅箔トポロジ・S11 共振曲線・FDTD 波面・T1/T2 写真 | **スミスチャート**、**Serif 体**、汎用リロード矢印、マウスカーソル、Wi-Fi 弧 |
| **写真** | `prepare_brand_photo.py` で事前焼き込みした T1 / T2＋`licenses.md` | 生カラー写真直貼り、CSS `filter` 疑似加工、`UNCALIBRATED` 映り込み放置 |
| **コピー** | 周波数・dB・秒数などの物理実測で静かに言い切る。**1 行コピー（見出し・宣言・タグライン）は末尾に「。」を付けない** | 根拠なき数値捏造、空疎な誇張語（`圧倒的`/`革新的`/`業界初`/`seamless`/`revolutionary` 等）、**1 行コピー末尾の「。」**、旧表現「人間を排除する」 |

---

## 6. 機械検証（`scripts/verify_design_system.py`）と他リポ参照契約

### 機械検証の検査項目
`python3 scripts/verify_design_system.py` は以下を自動判定し、1 件でも違反があれば終了コード `1` で止まる：
1. `brand.md`・`DESIGN.md`・`llms.txt`・`SKILL.md`・`tokens.json`・`media-tokens.json` のバージョン完全同期。
2. `tokens.json` / `tokens.css` / `tailwind.theme.css` / `media-tokens.json` 間の 4 色 HEX 整合と WCAG 2.1 実測値検算（`17.9 / 8.1 / 9.3 / 2.2`）。
3. 禁止色（`#1D4ED8` / `#1E40AF`）、`linear-gradient`/`radial-gradient`（CSS 内）、ぼかし影（`blur > 0`）の検出 0 件。
4. `brand/masters/` および `brand/generated/svg/` 全 SVG の `<text>` 0 件と `svg_audit.py` **`100/100`**。
5. `brand/generated/png/`（15 点以上）・`web-icons/`（必須 8 点以上）・`brand/icons/`（24 点＝ブランド 18 点＋App 操作 6 点＋`geneon-icons-sprite.svg`＋`manifest.json`）の存在検証。
6. `brand/index.html` と `docs/index.html` の存在と一致確認。
7. Lean 4 形式チェッカー（`specs/design-spec-lean/` → `scripts/check_repo.sh <target>`）で任意リポジトリの 16 公理違反を 0 件検証。

### 一方向参照と昇格ゲート（3 リポ境界）
- **`geneon-design`（本リポ）** は唯一の正本。`geneon-studio` や `geneon-web` を **絶対に参照しない**。
- **`geneon-web`**（公開 LP）および **`geneon-studio`**（スライド・動画・ポスター・グラフィック）は、隣の `../geneon-design`（または環境変数 `GENEON_DESIGN_DIR`）を一方向に参照し、トークン・ロゴ・アイコンをローカル複製しない。
- `geneon-studio` で試作・検品して **確定した再利用資産（ロゴ原版・トークン・UI 部品・写真処理ルール）だけ** を昇格ゲート経由で本リポへ収録する。
