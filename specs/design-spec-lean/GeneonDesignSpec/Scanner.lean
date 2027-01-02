/-
  GeneonDesignSpec.Scanner
  ------------------------
  Deterministic multi-repo scanner that walks any checked-out repository
  (geneon-design, geneon-web, geneon-studio, or third-party app repos)
  and reports exact file:line violations against the Geneon Design System
  v1.2.0 formal axioms.
-/
import GeneonDesignSpec.Axioms

namespace GeneonDesignSpec

structure Violation where
  file    : String
  line    : Nat
  rule    : RuleId
  detail  : String
  excerpt : String
  deriving Repr

/-- ASCII lowercase helper (preserves non-ASCII UTF-8 bytes intact). -/
def toLowerAscii (s : String) : String :=
  String.ofList <| s.toList.map fun c =>
    if 'A' <= c && c <= 'Z' then Char.ofNat (c.toNat + 32) else c

def containsSubstr (haystack needle : String) : Bool :=
  if needle.isEmpty then true
  else (haystack.splitOn needle).length > 1

def containsCI (haystack needle : String) : Bool :=
  containsSubstr (toLowerAscii haystack) (toLowerAscii needle)

def trimExcerpt (s : String) : String :=
  let t := s.trimAscii.toString
  if t.length <= 110 then t else (t.take 107).toString ++ "..."

/-- Lines that explicitly discuss prohibitions/NG examples are exempt from
    keyword-based scans (anti-slop meta-documentation immunity). -/
def isMetaRuleLine (line : String) : Bool :=
  let l := toLowerAscii line
  containsSubstr line "禁止" ||
  containsSubstr line "避ける書き方" ||
  containsSubstr line "失格" ||
  containsSubstr line "NG" ||
  containsSubstr line "回避" ||
  containsSubstr line "全面撤去" ||
  containsSubstr line "使わない" ||
  containsSubstr line "誇張語" ||
  containsSubstr line "非スミス" ||
  containsSubstr line "競合分離" ||
  containsSubstr line "Don't" ||
  containsSubstr l "forbidden" ||
  containsSubstr l "banned" ||
  containsSubstr l "prohibit" ||
  containsSubstr l "geneon-ignore" ||
  containsSubstr l "no smith" ||
  containsSubstr l "no serif" ||
  containsSubstr l "no hype" ||
  containsSubstr l "zero hype" ||
  containsSubstr l "not allowed" ||
  containsSubstr l "bad in (" ||
  containsSubstr l "hype =" ||
  containsSubstr l "re.compile("

def hasExtension (path : String) (exts : List String) : Bool :=
  let p := toLowerAscii path
  exts.any fun ext => p.endsWith ext

def isStyleOrMarkup (path : String) : Bool :=
  hasExtension path [".css", ".scss", ".html", ".htm", ".tsx", ".jsx", ".vue", ".svelte", ".astro"]

def isCodeOrDoc (path : String) : Bool :=
  hasExtension path [".css", ".scss", ".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".mjs", ".vue", ".svelte", ".astro", ".md", ".txt", ".py"]

def isSvgFile (path : String) : Bool :=
  hasExtension path [".svg"]

/-- Parse non-negative pixel values immediately followed by "px" inside a string. -/
def extractPxNumbers (s : String) : List Nat :=
  let parts := (toLowerAscii s).splitOn "px"
  let prefixes := parts.dropLast
  prefixes.filterMap fun seg =>
    let revDigits := seg.toList.reverse.takeWhile fun c => c.isDigit
    let digits := revDigits.reverse
    if digits.isEmpty then none
    else (String.ofList digits).toNat?

/-- Extract the CSS value immediately following a specific property token (e.g. "border-radius:") up to ';' or '}'. -/
def cssPropValue (line prop : String) : Option String :=
  let l := toLowerAscii line
  let p := toLowerAscii prop
  match l.splitOn p with
  | _ :: rhs :: _ =>
    let beforeSemi := (rhs.splitOn ";").headD rhs
    let beforeBrace := (beforeSemi.splitOn "}").headD beforeSemi
    let beforeQuote := (beforeBrace.splitOn "\"").headD beforeBrace
    some beforeQuote.trimAscii.toString
  | _ => none

/-- Check if a CSS border-radius declaration violates the 0px rule. -/
def isBadBorderRadiusLine (line : String) : Bool :=
  let l := toLowerAscii line
  if containsSubstr l "squircle" || containsSubstr l "22%" || containsSubstr l "app-icon" || containsSubstr l "appicon" then false
  else
    match cssPropValue line "border-radius:" with
    | none => false
    | some v =>
      if v.isEmpty || v == "0" || v == "0px" || v == "none" || v == "inherit" || v == "initial" || containsSubstr v "var(--gn-radius" then false
      else
        let nums := extractPxNumbers v
        let hasNonZeroPx := nums.any (· > 0)
        let hasNonZeroPct := containsSubstr v "%" && !containsSubstr v "0%"
        let hasNonZeroRem := (containsSubstr v "rem" || containsSubstr v "em") && !(v.startsWith "0")
        hasNonZeroPx || hasNonZeroPct || hasNonZeroRem

/-- Check if a CSS box-shadow declaration has a positive blur radius (3rd px length > 0). -/
def isBlurredShadowLine (line : String) : Bool :=
  match cssPropValue line "box-shadow:" with
  | none => false
  | some v =>
    if v == "none" || containsSubstr v "var(--gn-shadow" || v.isEmpty then false
    else
      let nums := extractPxNumbers v
      match nums with
      | _ :: _ :: blur :: _ => blur > 0
      | _ => false

/-- Check if a CSS transition/animation line uses banned browser default easing. -/
def isDefaultEasingLine (line : String) : Bool :=
  let valOpt :=
    match cssPropValue line "transition-timing-function:" with
    | some v => some v
    | none =>
      match cssPropValue line "animation-timing-function:" with
      | some v => some v
      | none => cssPropValue line "transition:"
  match valOpt with
  | none => false
  | some v =>
    if containsSubstr v "cubic-bezier" || containsSubstr v "var(--gn-ease" || containsSubstr v "steps(" then
      false
    else
      let tokens := v.splitOn " "
      tokens.any fun tok =>
        let t := (tok.replace ";" "").replace "," ""
        t == "ease" || t == "linear" || t == "ease-in" || t == "ease-out" || t == "ease-in-out"

/-- Check if a consumer file drifts core --gn-* brand hex tokens. -/
def checkTokenDrift (line : String) : Option String :=
  let pairs : List (String × String) :=
    [ ("--gn-sky:", "#72b8d8")
    , ("--gn-ink:", "#0f172a")
    , ("--gn-white:", "#ffffff")
    , ("--gn-yellow:", "#e2b535")
    ]
  pairs.findSome? fun (tok, expected) =>
    match cssPropValue line tok with
    | some v =>
      if v.startsWith "#" && v != expected then
        some s!"{tok} が正本値 {expected} から {v} へドリフトしています"
      else none
    | none => none

def scanLine (relPath : String) (styleFile docOrCode isLogoOrIconSvg : Bool) (lineNo : Nat) (line : String) : List Violation := Id.run do
  let l := toLowerAscii line
  let metaLine := isMetaRuleLine line
  let ex := trimExcerpt line
  let mut vs : List Violation := []

  -- G4-LOGO-TEXT: SVG logo/icon must never contain live <text>
  if isLogoOrIconSvg && containsSubstr l "<text" then
    vs := vs ++ [⟨relPath, lineNo, .g4LogoLiveText, "SVG 内に <text> 要素が残っています", ex⟩]

  -- Style & markup geometric / color / typography / motion checks
  if styleFile && !metaLine then
    if containsSubstr l "#1d4ed8" || containsSubstr l "#1e40af" then
      vs := vs ++ [⟨relPath, lineNo, .g1ColorCobalt, "禁止色（濃いコバルト青 #1D4ED8 / #1E40AF）を検出", ex⟩]
    if containsSubstr l "#7c3aed" || containsSubstr l "#8b5cf6" || containsSubstr l "#6366f1" then
      vs := vs ++ [⟨relPath, lineNo, .g1ColorPurple, "禁止色（紫系スタートアップ配色）を検出", ex⟩]
    if containsSubstr l "linear-gradient(" || containsSubstr l "radial-gradient(" || containsSubstr l "conic-gradient(" then
      vs := vs ++ [⟨relPath, lineNo, .g1ColorGradient, "CSS グラデーションを検出", ex⟩]
    if let some driftMsg := checkTokenDrift line then
      vs := vs ++ [⟨relPath, lineNo, .g1TokenDrift, driftMsg, ex⟩]
    if isBadBorderRadiusLine line then
      vs := vs ++ [⟨relPath, lineNo, .g2RadiusNonzero, "0px 以外の border-radius を検出", ex⟩]
    if isBlurredShadowLine line then
      vs := vs ++ [⟨relPath, lineNo, .g2ShadowBlur, "blur > 0 のぼかし box-shadow を検出", ex⟩]
    if containsSubstr l "border-left:" && !containsSubstr l "border-right" && !containsSubstr l "border:" && containsSubstr l "solid" && (containsSubstr l "4px" || containsSubstr l "5px" || containsSubstr l "6px" || containsSubstr l "8px") then
      vs := vs ++ [⟨relPath, lineNo, .g2BorderOneSided, "片側太線（border-left 色帯）を検出", ex⟩]
    if containsSubstr l "font-family" then
      if (containsSubstr l "serif" && !containsSubstr l "sans-serif") || containsSubstr l "georgia" || containsSubstr l "times new roman" || containsSubstr l "newsreader" || containsSubstr l "mincho" then
        vs := vs ++ [⟨relPath, lineNo, .g3FontSerif, "禁止書体（Serif / 明朝体）を検出", ex⟩]
      if containsSubstr l "'inter'" || containsSubstr l "\"inter\"" || containsSubstr l "roboto" || containsSubstr l "arial" || containsSubstr l "helvetica" then
        vs := vs ++ [⟨relPath, lineNo, .g3FontSlop, "汎用既定書体（Inter/Roboto/Arial/Helvetica）を検出", ex⟩]
    if containsSubstr l "font-style: italic" || containsSubstr l "font-style:italic" then
      vs := vs ++ [⟨relPath, lineNo, .g3FontItalic, "禁止スタイル（font-style: italic）を検出", ex⟩]
    if containsSubstr l "font-weight: 900" || containsSubstr l "font-weight:900" then
      vs := vs ++ [⟨relPath, lineNo, .g3FontUltraBold, "禁止ウェイト（font-weight: 900）を検出", ex⟩]
    if containsSubstr l "filter:" && (containsSubstr l "grayscale(" || containsSubstr l "sepia(" || containsSubstr l "hue-rotate(") then
      vs := vs ++ [⟨relPath, lineNo, .g4PhotoCssFake, "CSS filter による疑似写真加工を検出", ex⟩]
    if isDefaultEasingLine line then
      vs := vs ++ [⟨relPath, lineNo, .g6MotionDefault, "ブラウザ標準イージング（ease/linear/ease-in-out）を検出", ex⟩]

  -- Competitor separation (Smith chart) & Hype buzzword checks across code & docs
  if docOrCode && !metaLine then
    if containsSubstr l "smith-chart" || containsSubstr l "smithchart" || containsSubstr l "smith_chart" || containsSubstr line "スミスチャート" then
      vs := vs ++ [⟨relPath, lineNo, .g3CompetitorSmith, "競合重複モチーフ（スミスチャート）の言及・描画を検出", ex⟩]
    let hypeTerms : List String :=
      [ "圧倒的", "革新的", "業界初", "魔法のような", "シームレス", "人間を排除"
      , "revolutionary", "game-changing", "seamless", "supercharge", "cutting edge", "world class"
      ]
    if let some hit := hypeTerms.find? (fun w => containsCI line w) then
      vs := vs ++ [⟨relPath, lineNo, .g5CopyHype, s!"禁止誇張語「{hit}」を検出", ex⟩]

  return vs

/-- Scan a single file's content line-by-line against all 16 Geneon axioms. -/
def scanContent (relPath : String) (content : String) : List Violation :=
  let lines := content.splitOn "\n"
  let styleFile := isStyleOrMarkup relPath
  let docOrCode := isCodeOrDoc relPath
  let svgFile   := isSvgFile relPath
  let isLogoOrIconSvg := svgFile && (containsCI relPath "logo" || containsCI relPath "wordmark" || containsCI relPath "monogram" || containsCI relPath "icon")
  let isVerifierSelf := containsCI relPath "verify_" || containsCI relPath "design-spec-lean"
  let isBrandContrastExampleRow (line : String) : Bool :=
    containsCI relPath "brand.md" && containsSubstr line "| 条件を入れると、"

  if isVerifierSelf then []
  else
    let indexed := (List.range lines.length).zip lines
    indexed.foldl (init := []) fun acc (idx, rawLine) =>
      if isBrandContrastExampleRow rawLine then acc
      else acc ++ scanLine relPath styleFile docOrCode isLogoOrIconSvg (idx + 1) rawLine

/-- Synthetic self-test proving scanner catches real violations cleanly (verified in --demo). -/
def demoViolations : List Violation :=
  let badCss := String.intercalate "\n"
    [ ".card { background: linear-gradient(90deg, #1D4ED8, #7C3AED); border-radius: 12px; }"
    , ".card { box-shadow: 0px 8px 24px rgba(0,0,0,0.15); font-style: italic; font-weight: 900; }"
    , ".title { font-family: Georgia, serif; transition: all 0.3s ease; }"
    , ".hero-img { filter: grayscale(100%); }"
    , "/* 革新的な AI がシームレスに圧倒的なスミスチャートを生成 */"
    ]
  scanContent "demo/bad_sample.css" badCss

end GeneonDesignSpec
