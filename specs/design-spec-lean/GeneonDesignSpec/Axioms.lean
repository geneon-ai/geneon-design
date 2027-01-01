/-
  GeneonDesignSpec.Axioms
  -----------------------
  Formal Lean 4 specification for Geneon Design System v1.0.0.
  Zero `sorry`, zero `admit`, zero `native_decide` — every mathematical
  brand guarantee (WCAG 2.1 contrast, 0px architectural corners, strict
  spacing ladder) is kernel-checked.
-/

namespace GeneonDesignSpec

/-- Official 4-color lock palette (sRGB 0..255). -/
structure Rgb where
  r : Nat
  g : Nat
  b : Nat
  deriving Repr, DecidableEq

def colorSky     : Rgb := ⟨0x38, 0xBD, 0xF8⟩ -- #38BDF8
def colorInk     : Rgb := ⟨0x0F, 0x17, 0x2A⟩ -- #0F172A
def colorWhite   : Rgb := ⟨0xFF, 0xFF, 0xFF⟩ -- #FFFFFF
def colorYellow  : Rgb := ⟨0xFA, 0xCC, 0x15⟩ -- #FACC15
def colorInkMute : Rgb := ⟨0x33, 0x41, 0x55⟩ -- #334155

/-- Precomputed IEC 61966-2-1 sRGB linearized channel values scaled by 10^6
    for exact kernel arithmetic on the locked brand channels. -/
def linChannelX1e6 (c : Nat) : Nat :=
  match c with
  | 0x0F =>   4777  -- (15/255)
  | 0x15 =>   7499  -- (21/255)
  | 0x17 =>   8568  -- (23/255)
  | 0x2A =>  23153  -- (42/255)
  | 0x33 =>  33105  -- (51/255)
  | 0x38 =>  39546  -- (56/255)
  | 0x41 =>  52861  -- (65/255)
  | 0x55 =>  90842  -- (85/255)
  | 0xBD => 508881  -- (189/255)
  | 0xCC => 603827  -- (204/255)
  | 0xF8 => 938686  -- (248/255)
  | 0xFA => 955973  -- (250/255)
  | 0xFF => 1000000 -- (255/255)
  | _    => (c * c * 1000000) / (255 * 255)

/-- Relative luminance scaled by 10^6 (WCAG 2.1 coefficients 0.2126, 0.7152, 0.0722). -/
def relLumX1e6 (c : Rgb) : Nat :=
  (2126 * linChannelX1e6 c.r + 7152 * linChannelX1e6 c.g + 722 * linChannelX1e6 c.b) / 10000

/-- WCAG 2.1 contrast ratio scaled by 10 (e.g., 83 = 8.3:1, 179 = 17.9:1). -/
def contrastX10 (a b : Rgb) : Nat :=
  let la := relLumX1e6 a
  let lb := relLumX1e6 b
  let hi := if la >= lb then la else lb
  let lo := if la >= lb then lb else la
  ((hi + 50000) * 10 + (lo + 50000) / 2) / (lo + 50000)

-- Kernel-verified WCAG 2.1 theorems for the locked Geneon v1.0.0 palette:
theorem ink_on_white_is_aaa : contrastX10 colorInk colorWhite >= 70 := by decide
theorem ink_on_yellow_is_aaa : contrastX10 colorInk colorYellow >= 70 := by decide
theorem ink_on_sky_is_aaa : contrastX10 colorInk colorSky >= 70 := by decide
theorem white_on_ink_is_aaa : contrastX10 colorWhite colorInk >= 70 := by decide
theorem ink_muted_on_white_is_aaa : contrastX10 colorInkMute colorWhite >= 70 := by decide
theorem white_on_sky_fails_aa : contrastX10 colorWhite colorSky < 45 := by decide

theorem exact_wcag_ratios :
    contrastX10 colorInk colorWhite = 179 ∧
    contrastX10 colorInk colorYellow = 117 ∧
    contrastX10 colorInk colorSky = 83 ∧
    contrastX10 colorWhite colorSky = 21 := by decide

/-- Strict 13-step spacing ladder from DESIGN.md §2-2. -/
def spacingLadder : List Nat :=
  [0, 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96]

def isValidSpacing (px : Nat) : Bool :=
  spacingLadder.contains px

theorem spacing_ladder_strictly_increasing :
    spacingLadder.Pairwise (· < ·) := by decide

theorem arbitrary_spacing_rejected :
    isValidSpacing 10 = false ∧ isValidSpacing 18 = false ∧ isValidSpacing 36 = false := by decide

/-- Strict architectural 0px corner radius rule (DESIGN.md §2-3). -/
inductive SurfaceKind
  | standardUI
  | osAppIconSquircle
  deriving Repr, DecidableEq

def isValidRadius (kind : SurfaceKind) (radiusPx : Nat) (radiusPct : Nat) : Bool :=
  match kind with
  | .standardUI        => radiusPx == 0 && radiusPct == 0
  | .osAppIconSquircle => radiusPx == 0 && radiusPct == 22

theorem standard_ui_forbids_rounded_cards :
    isValidRadius .standardUI 8 0 = false ∧
    isValidRadius .standardUI 12 0 = false ∧
    isValidRadius .standardUI 0 0 = true := by decide

/-- Formal Axiom / Rule catalog checked across target repositories. -/
inductive RuleId
  | g1ColorCobalt
  | g1ColorPurple
  | g1ColorGradient
  | g1TokenDrift
  | g2RadiusNonzero
  | g2ShadowBlur
  | g2BorderOneSided
  | g3FontSerif
  | g3FontSlop
  | g3FontItalic
  | g3FontUltraBold
  | g3CompetitorSmith
  | g4PhotoCssFake
  | g4LogoLiveText
  | g5CopyHype
  | g6MotionDefault
  deriving Repr, DecidableEq

structure RuleMeta where
  id      : RuleId
  code    : String
  group   : String
  title   : String
  fixHint : String
  docRef  : String
  deriving Repr

def ruleMeta (r : RuleId) : RuleMeta :=
  match r with
  | .g1ColorCobalt =>
    ⟨r, "G1-COLOR-COBALT", "Color", "濃いコバルト青（#1D4ED8 / #1E40AF）の禁止",
     "水色 #38BDF8（--gn-sky）と墨 #0F172A（--gn-ink）の4色パレットへ置き換えてください。",
     "brand.md §3"⟩
  | .g1ColorPurple =>
    ⟨r, "G1-COLOR-PURPLE", "Color", "紫・ネオン系スタートアップ配色の禁止",
     "4色ロック（#38BDF8 / #0F172A / #FFFFFF / #FACC15）のみを使用してください。",
     "brand.md §3"⟩
  | .g1ColorGradient =>
    ⟨r, "G1-COLOR-GRADIENT", "Color", "CSS グラデーション（linear/radial/conic-gradient）の禁止",
     "背景・帯は4色ベタ塗り＋純 SVG 方眼（.gn-blueprint）または網点ドット径変化で表現してください。",
     "brand.md §3 / DESIGN.md §5"⟩
  | .g1TokenDrift =>
    ⟨r, "G1-TOKEN-DRIFT", "TokenSSOT", "Geneon 主要トークン値の独自改変（ドリフト）禁止",
     "--gn-sky=#38BDF8 / --gn-ink=#0F172A / --gn-white=#FFFFFF / --gn-yellow=#FACC15 を正本からそのまま参照してください。",
     "DESIGN.md §1, §6"⟩
  | .g2RadiusNonzero =>
    ⟨r, "G2-RADIUS-NONZERO", "Geometry", "角丸 0px 原則違反（丸四角カード・角丸ボタン禁止）",
     "border-radius: 0px に統一してください（OS アプリアイコンの 22% スクワークルのみ例外）。",
     "DESIGN.md §2-3"⟩
  | .g2ShadowBlur =>
    ⟨r, "G2-SHADOW-BLUR", "Geometry", "ぼかし影（blur > 0）の禁止",
     "ぼかし半径 0px のハードオフセット影（例: 4px 4px 0 #0F172A）のみ使用してください。",
     "DESIGN.md §2-3"⟩
  | .g2BorderOneSided =>
    ⟨r, "G2-BORDER-ONESIDED", "Geometry", "片側ボーダー（border-left 色帯スロップ）の禁止",
     "カード・枠は全周 3px または 4px solid #0F172A の均一枠にしてください。",
     "DESIGN.md §2-3, §5"⟩
  | .g3FontSerif =>
    ⟨r, "G3-FONT-SERIF", "Typography", "Serif 体・明朝体の禁止（競合 ArenaPhysica 分離）",
     "IBM Plex Sans JP / LINE Seed JP / IBM Plex Mono のサンセリフ＋等幅のみを使用してください。",
     "brand.md §4 / DESIGN.md §5"⟩
  | .g3FontSlop =>
    ⟨r, "G3-FONT-SLOP", "Typography", "汎用既定書体（Inter / Roboto / Arial / Helvetica）の禁止",
     "公式書体トークン（--gn-font-sans / --gn-font-display / --gn-font-mono）を使用してください。",
     "brand.md §4"⟩
  | .g3FontItalic =>
    ⟨r, "G3-FONT-ITALIC", "Typography", "斜体（font-style: italic）の禁止",
     "font-style: normal に戻し、強調はウェイト（最大 700）または黄ハイライトで行ってください。",
     "brand.md §4"⟩
  | .g3FontUltraBold =>
    ⟨r, "G3-FONT-ULTRABOLD", "Typography", "900（Ultra-bold / Black）ウェイトの禁止",
     "font-weight は最大 700（Bold）までに抑えてください。",
     "brand.md §4"⟩
  | .g3CompetitorSmith =>
    ⟨r, "G3-COMPETITOR-SMITH", "CompetitorSep", "スミスチャートの禁止（競合 ArenaPhysica 分離）",
     "64x64 銅箔トポロジ、S11 共振曲線、量子化 2D FDTD 波面へ置き換えてください。",
     "brand.md §6-1 / DESIGN.md §5"⟩
  | .g4PhotoCssFake =>
    ⟨r, "G4-PHOTO-CSSFAKE", "PhotoPipeline", "CSS filter による実写疑似加工の禁止",
     "geneon-design/scripts/prepare_brand_photo.py で T1/T2 事前焼き込みした画像を使用してください。",
     "brand.md §6-2"⟩
  | .g4LogoLiveText =>
    ⟨r, "G4-LOGO-TEXT", "LogoIntegrity", "SVG ロゴ・アイコン内のライブ <text> 残存禁止",
     "SVG 内の文字はすべてアウトライン化（<path>）し、<text> 要素を 0 件にしてください。",
     "brand.md §2 / DESIGN.md §5"⟩
  | .g5CopyHype =>
    ⟨r, "G5-COPY-HYPE", "VoiceTone", "空疎な誇張語・禁止バズワードの禁止",
     "周波数・S11・所要時間・基板材質などの物理的事実と具体値で静かに言い切ってください。",
     "brand.md §1 / DESIGN.md §5"⟩
  | .g6MotionDefault =>
    ⟨r, "G6-MOTION-DEFAULT", "Motion", "ブラウザ標準イージング（ease / linear / ease-in-out）の禁止",
     "加重減速 cubic-bezier(0.22, 1, 0.36, 1) を使用し、transform と opacity のみ動かしてください。",
     "DESIGN.md §2-4"⟩

def allRules : List RuleId :=
  [ .g1ColorCobalt, .g1ColorPurple, .g1ColorGradient, .g1TokenDrift
  , .g2RadiusNonzero, .g2ShadowBlur, .g2BorderOneSided
  , .g3FontSerif, .g3FontSlop, .g3FontItalic, .g3FontUltraBold, .g3CompetitorSmith
  , .g4PhotoCssFake, .g4LogoLiveText
  , .g5CopyHype, .g6MotionDefault
  ]

theorem sixteen_axioms_registered : allRules.length = 16 := by decide

end GeneonDesignSpec
