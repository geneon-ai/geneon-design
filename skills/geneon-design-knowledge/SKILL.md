---
name: geneon-design-knowledge
description: Canonical Geneon brand identity, design tokens, logo rules, Unbreakable EXPO Maximalism 7 Laws, T1/T2 photo pipeline, Media 4-Axis, 18 custom icons, LP, and Canva slide rules. Load before designing, coding, or reviewing any Geneon visual artifact.
---

# Geneon Design Knowledge (v1.2.0)

## Single Source of Truth (`geneon-design`)
- **Brand Rules**: `brand.md` (Brand core, JP Tone & Voice, Logo system, 4-color WCAG, EXPO 7 Laws, T1/T2 photo pipeline, Media 4-Axis, 18 custom icons)
- **Implementation Spec**: `DESIGN.md` (3-layer tokens, Typography scale, Spacing ladder, `.gn-*` component layer, Canva 16:9 `.pptx` rules, Do/Don't, Automated verifier)
- **Machine Tokens**: `tokens/tokens.json`, `tokens/tokens.css`, `tokens/tailwind.theme.css`, `tokens/media-tokens.json`
- **Assets**: `brand/masters/`, `brand/generated/`, `brand/icons/`, `assets/fonts/`, `assets/photos/`
- **Portal**: `brand/index.html` (`docs/index.html`)

## Hard Non-Negotiables
1. **Unidirectional Repo Discipline**: `geneon-web` and `geneon-studio` read `../geneon-design` (or `GENEON_DESIGN_DIR`) without duplicating tokens, logos, or icons. Heavy binaries go to `~/work/geneon-media/`.
2. **Logo**: `Geneon` pure custom wordmark (`+18.5°` slant across `G` and `e`, `R63/R28`, `SW=35/31`, kerning `[22,22,23,18,22]`) + standalone `G` monogram (`>=16px`). **NEVER stack `[G] Geneon` side-by-side.** Clear space `>= 0.5x`. NEVER place white logo/text on `#72B8D8` (`2.2:1`).
3. **2-Surface Architecture**:
   - **Brand Surface (`[data-surface="brand"]` — LP / Posters / Canva / Video)**: Calibrated `#72B8D8` (Sky >= 35%) + `#0F172A` (Ink 32%) + `#FFFFFF` (White 20%) + `#E2B535` (Copper Yellow 12%), `2px` precision ink borders, crisp `3/4/6px` hard offset shadows, `0px` corners, bottom-center morphing `.gn-nav-dock` on LP.
   - **System UI Surface (`[data-surface="app"]` — RF CAD / Solver Console, Dark Recommended + Light)**: Same `0px` corners & fonts (`tabular-nums`), but `1px` 3-tier borders, zero inline hard shadows, `32px/28px` dense controls, `100ms` zero-translate transitions, `Neutral 92% / Sky 5% / Yellow <= 3%`, canvas-only RF Multi-Trace colors.
   - NEVER use dark cobalt (`#1D4ED8`/`#1E40AF`), purple, gradients, blurred shadows, rounded SaaS cards, or single-sided `border-left` stripes.
4. **Typography**: `IBM Plex Sans JP` + `LINE Seed JP` + `IBM Plex Mono`. **NO Serif, NO Italic, NO 900 ultra-bold.** Strict Tailwind type scale and `0..96px` spacing ladder.
5. **Competitor Separation (ArenaPhysica)**: **NO Smith Charts and NO Serif fonts.** Use `64×64` binary copper RF topology, S11 resonance curve, quantized 2D FDTD `|E(x,y)|`, 3-layer PCB stack, and T1/T2 pre-baked real hardware photos.
6. **Unbreakable EXPO Maximalism (7 Laws) + Callout Bubbles (`.gn-bubble`)**: Follow the 7 Laws (`brand.md §5`), 5-layer Z-order (`L0..L4`), and channel density matrix (`90-100%` poster / `70-85%` Canva cover / `20-35%` LP hero corner accents / `20-30%` body & SaaS UI).
7. **Photo Processing**: Pre-bake every real photo with `python3 scripts/prepare_brand_photo.py` (T1 or T2). Zero raw color photos, zero CSS `filter` fakes, crop out `UNCALIBRATED`, log credits in `licenses.md`.
8. **Japanese Copy**: Core manifesto = `電磁界設計から人間を解放する` (old `人間を排除する` banned). **NEVER put trailing `。` on 1-line copy** (headings, taglines, slide titles, slogans). Grounded physical numbers, zero hype buzzwords (`圧倒的`, `革新的`, `業界初`, `シームレス`, `seamless`, `revolutionary`), never fabricate stats (use `{{placeholder}}` or `SAMPLE DATA`).
9. **Verify**: Run `python3 scripts/verify_design_system.py` and visually inspect renders before shipping.
