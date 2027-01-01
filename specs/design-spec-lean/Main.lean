import Lean.Data.Json
import GeneonDesignSpec

open GeneonDesignSpec

private def skipDirNames : List String :=
  [ ".git", "node_modules", ".lake", "target", "ckpt", "data"
  , "__pycache__", ".venv", ".next", ".astro", ".storybook", "qa", "runs"
  ]

private def shouldScanFile (p : System.FilePath) : Bool :=
  let s := p.toString
  isStyleOrMarkup s || isCodeOrDoc s || isSvgFile s

private partial def collectFiles (root dir : System.FilePath) : IO (List System.FilePath) := do
  let entries ← dir.readDir
  let mut out : List System.FilePath := []
  for entry in entries do
    let name := entry.fileName
    if skipDirNames.contains name then
      continue
    let full := entry.path
    let fmeta ← full.metadata
    if fmeta.type == .dir then
      let sub ← collectFiles root full
      out := out ++ sub
    else if fmeta.type == .file && shouldScanFile full then
      out := out ++ [full]
  return out

private def relPathFrom (root full : System.FilePath) : String :=
  let r := root.toString
  let f := full.toString
  let prefixSlash := if r.endsWith "/" then r else r ++ "/"
  if f.startsWith prefixSlash then
    (f.drop prefixSlash.length).toString
  else
    f

private def violationToJson (v : Violation) : Lean.Json :=
  let m := ruleMeta v.rule
  Lean.Json.mkObj
    [ ("file", Lean.Json.str v.file)
    , ("line", Lean.Json.num v.line)
    , ("rule", Lean.Json.str m.code)
    , ("group", Lean.Json.str m.group)
    , ("title", Lean.Json.str m.title)
    , ("detail", Lean.Json.str v.detail)
    , ("fixHint", Lean.Json.str m.fixHint)
    , ("docRef", Lean.Json.str m.docRef)
    , ("excerpt", Lean.Json.str v.excerpt)
    ]

private def printHumanReport (repoPath : String) (fileCount : Nat) (vs : List Violation) : IO Unit := do
  IO.println s!"============================================================"
  IO.println s!" Geneon Design System v1.1.0 — Lean 4 違反チェッカー"
  IO.println s!" Target : {repoPath}"
  IO.println s!" Scanned: {fileCount} files | Axioms: {allRules.length} | Violations: {vs.length}"
  IO.println s!"============================================================"
  if vs.isEmpty then
    IO.println "[PASS] デザインガイド違反は 0 件です。"
  else
    IO.println s!"[FAIL] {vs.length} 件のデザインガイド違反が見つかりました:\n"
    for v in vs do
      let m := ruleMeta v.rule
      IO.println s!"  {v.file}:{v.line}  [{m.code}] {v.detail}"
      IO.println s!"    行抜粋 : {v.excerpt}"
      IO.println s!"    修正案 : {m.fixHint} ({m.docRef})"

private def printUsage : IO Unit := do
  IO.println "Usage:"
  IO.println "  check-geneon --demo [--json]"
  IO.println "  check-geneon --repo <target-dir> [--json]"

def main (args : List String) : IO UInt32 := do
  let mut isDemo := false
  let mut asJson := false
  let mut repoArg : Option String := none
  let mut rest := args
  while !rest.isEmpty do
    match rest with
    | "--demo" :: tl =>
      isDemo := true; rest := tl
    | "--json" :: tl =>
      asJson := true; rest := tl
    | "--repo" :: dir :: tl =>
      repoArg := some dir; rest := tl
    | "-h" :: _ | "--help" :: _ =>
      printUsage; return 0
    | other :: _ =>
      IO.eprintln s!"Unknown argument: {other}"
      printUsage
      return 2
    | [] => break

  if isDemo then
    let vs := demoViolations
    if asJson then
      let obj := Lean.Json.mkObj
        [ ("mode", Lean.Json.str "demo")
        , ("axioms", Lean.Json.num allRules.length)
        , ("wcagInkOnSky", Lean.Json.num (contrastX10 colorInk colorSky))
        , ("wcagWhiteOnSky", Lean.Json.num (contrastX10 colorWhite colorSky))
        , ("caughtViolations", Lean.Json.num vs.length)
        , ("valid", Lean.Json.bool (vs.length >= 9))
        , ("violations", Lean.Json.arr (vs.toArray.map violationToJson))
        ]
      IO.println obj.compress
    else
      IO.println s!"[DEMO OK] Lean 4 カーネル証明済み WCAG (Ink/Sky={contrastX10 colorInk colorSky}/10, White/Sky={contrastX10 colorWhite colorSky}/10), 16 公理登録済み。"
      IO.println s!"[DEMO OK] 意図的な違反サンプルから {vs.length} 件を検出:"
      for v in vs do
        let m := ruleMeta v.rule
        IO.println s!"  L{v.line} [{m.code}] {v.detail}"
    return 0

  let targetStr := repoArg.getD "."
  let targetPath : System.FilePath := targetStr
  if !(← targetPath.pathExists) then
    IO.eprintln s!"Target directory not found: {targetStr}"
    return 2

  let files ← collectFiles targetPath targetPath
  let mut allViolations : List Violation := []
  for f in files do
    try
      let content ← IO.FS.readFile f
      let rel := relPathFrom targetPath f
      let vs := scanContent rel content
      allViolations := allViolations ++ vs
    catch _ =>
      continue

  if asJson then
    let obj := Lean.Json.mkObj
      [ ("repo", Lean.Json.str targetStr)
      , ("scannedFiles", Lean.Json.num files.length)
      , ("axioms", Lean.Json.num allRules.length)
      , ("pass", Lean.Json.bool allViolations.isEmpty)
      , ("violationCount", Lean.Json.num allViolations.length)
      , ("violations", Lean.Json.arr (allViolations.toArray.map violationToJson))
      ]
    IO.println obj.compress
  else
    printHumanReport targetStr files.length allViolations

  return if allViolations.isEmpty then 0 else 1
