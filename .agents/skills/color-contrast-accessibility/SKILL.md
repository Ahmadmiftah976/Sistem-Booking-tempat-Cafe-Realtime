---
name: color-contrast-accessibility
description: Audits and fixes color contrast against WCAG 2.2 (1.4.3 text, 1.4.11 non-text, 1.4.1 use of color), reports APCA Lc as an advisory second opinion, and adds non-color cues to links, form errors, charts and status badges. Ships a script that checks every token pair in one run. Use when text or icons look faint, a page failed an accessibility scan, placeholder, disabled or border colors need checking, dark mode pairs are untested, or status is shown by color alone.
license: MIT
---

# Color contrast accessibility

Done well means every foreground/background pair that ships has a measured ratio that
meets its WCAG 2.2 threshold, the fix changes the token rather than one component, and
no meaning depends on hue alone. "Looks fine on my monitor" is not a measurement.

## Thresholds that decide pass or fail

| What | Criterion | AA | AAA |
|---|---|---|---|
| Body text, labels, placeholder, link text | 1.4.3 | 4.5:1 | 7:1 (1.4.6) |
| Large text: at least 24px regular or 18.66px (14pt) bold | 1.4.3 | 3:1 | 4.5:1 |
| UI component boundaries needed to identify the control (input border, toggle track, checkbox) | 1.4.11 | 3:1 against adjacent colors | - |
| Meaningful graphics (chart lines, icon-only buttons, focus indicators) | 1.4.11 | 3:1 | - |
| Information carried by color | 1.4.1 | Needs a second cue | - |

Exempt: disabled controls, pure decoration, logos and brand names, text inside photos
that is incidental. Placeholder text is **not** exempt; it is real text. Ratios are not
rounded: 4.48:1 fails 4.5:1.

APCA (the candidate method for a future WCAG 3) is perceptually better, especially for
dark mode and thin fonts, but it is not a conformance requirement today. Report it as
advice; never mark a WCAG-passing pair as a failure on APCA alone unless the user asked
for APCA conformance. Rough APCA guides: Lc 90 preferred for long body text, Lc 75
minimum for body text, Lc 60 for other content text, Lc 45 for large headings, Lc 30
for placeholder or incidental text, Lc 15 for non-text that must be discernible.

## Workflow

- [ ] Read `AGENTS.md` and find where colors live: CSS custom properties, Tailwind
      `@theme`, a tokens JSON, a theme file. Audit tokens, not hard-coded instances.
- [ ] Build the pair list: every text role on every surface it appears on, both themes.
- [ ] Run the script over the pairs; record failures with ratio and APCA Lc.
- [ ] Check non-text: input borders, focus rings, chart series, icons, toggles.
- [ ] Check 1.4.1: links in body text, form errors, status, charts, required fields.
- [ ] Fix at the token level; re-run until zero failures.
- [ ] Spot-check rendered pages (overlays, images, gradients) the token list cannot see.

### 1. Inventory color pairs

```bash
rg -n --no-heading -o '#[0-9a-fA-F]{3,8}\b|oklch\([^)]*\)|rgba?\([^)]*\)|hsla?\([^)]*\)' \
  --glob '!**/node_modules/**' --glob '*.{css,scss,ts,tsx,js,jsx,vue,svelte,json}' | sort | uniq -c | sort -rn | head -50
rg -n -- '--color-[a-z0-9-]+\s*:' src styles app 2>/dev/null   # custom properties
```

Pair by usage, not by permutation: `text-muted` on `surface`, `surface-raised` and
`surface-sunken`; `on-primary` on `primary`, `primary-hover` and `primary-active`. A
hover background that darkens can drop the label below 4.5:1 while the default passes.

The script reads hex and `rgb()`. Convert OKLCH or HSL values first (browser devtools,
or `getComputedStyle` in a Playwright run returns `rgb()`/`oklch()` per engine), and
for translucent colors give the 8-digit hex so it is composited over the real surface.

### 2. Measure

```bash
python3 scripts/contrast_audit.py "#6b7280" "#ffffff"
python3 scripts/contrast_audit.py "#ffffff" "#2563eb" --kind large
python3 scripts/contrast_audit.py --pairs contrast-pairs.csv      # exits 1 on any failure
```

```csv
name,fg,bg,kind
body on surface,#1f2937,#ffffff,text
muted on raised,#6b7280,#f9fafb,text
placeholder,#9ca3af,#ffffff,text
input border,#d1d5db,#ffffff,ui
focus ring on surface,#2563eb,#ffffff,ui
dark body,#e5e7eb,#111827,text
```

`kind` is `text` (4.5), `large` (3.0) or `ui` (3.0). Keep `contrast-pairs.csv` in the
repo next to the tokens so the check can run in CI.

For rendered pages, axe-core catches text contrast it can compute (it skips text on
images and gradients and reports those as "needs review"):

```bash
npx @axe-core/cli http://localhost:3000 --tags wcag2aa   # needs network for npx on first run
```

### 3. Fix

| Failure | Fix |
|---|---|
| Muted text slightly under 4.5:1 | Darken the token in OKLCH by lowering L in 0.02 steps; keep hue and chroma |
| Brand color fails as text on white | Keep brand for fills; add a darker `brand-text` token for text and links |
| White label on brand button fails | Darken the button token, or switch label to near-black if the brand is light |
| Placeholder fails | Raise to the muted-text token; never rely on placeholder as the label anyway |
| Input border at 1.5:1 | Darken to 3:1, or keep the light border and add a 3:1 background fill difference |
| Text over photos | Scrim (`linear-gradient` overlay) measured at the worst pixel under the text, or move text off the image |
| Dark mode text too bright and vibrating | Use off-white (around `#e5e7eb`) on not-quite-black; APCA helps tune this |
| Focus ring invisible on primary button | Two-tone ring: `outline: 2px solid` plus `box-shadow` in the surface color as offset |

Change the token once and let components inherit. If a component hard-codes a color,
replace it with the token in the same change.

## Non-color cues (1.4.1)

| Pattern | Required second cue |
|---|---|
| Links inside paragraphs | Underline (default) or 3:1 contrast with surrounding text plus underline on hover and focus. Underline is the safe default |
| Form error | Icon plus error text near the field, `aria-invalid="true"`, `aria-describedby` to the message |
| Required field | Text "(required)" or an asterisk explained at the top of the form |
| Status badge (ok/warn/fail) | Icon shape or text label, not just green/amber/red |
| Chart series | Direct labels, distinct markers or dash patterns; legend order matches line order |
| Selected tab or nav item | Weight, underline bar or background shape, plus `aria-selected`/`aria-current` |
| Diff views | `+`/`-` gutter markers as well as green/red |

Simulate color vision deficiency in Chrome DevTools (Rendering panel, "Emulate vision
deficiencies") and confirm every state is still distinguishable.

## Gotchas

- Opacity-based text (`opacity: 0.6`, `text-white/70`) changes contrast per surface.
  Measure it composited on each surface it sits on, or replace it with solid tokens.
- `color-mix()` and relative color syntax generate hover states that nobody measured.
  Resolve them and add them to the pairs file.
- Anti-aliasing makes thin weights (300 and below) read lighter than the ratio implies.
  Treat light-weight text as needing more than the minimum; APCA reflects this.
- Focus indicators need 3:1 against the adjacent background, which differs between the
  page surface and a colored button. Check both.
- Dark mode is a separate audit. A palette that passes in light often fails on muted
  text and borders in dark.
- Brand guidelines do not override WCAG. Offer an accessible variant token and state the
  ratio of the brand original so the owner can decide with numbers.

## Verification

1. `python3 scripts/contrast_audit.py --pairs contrast-pairs.csv` exits 0 in both themes.
2. axe run on key pages shows no `color-contrast` violations; "needs review" items were
   checked by hand at the worst pixel.
3. A grayscale screenshot (DevTools vision emulation "achromatopsia") still shows every
   error, status and selection state.
4. Keyboard-tab through one page: the focus ring is visible on every control type.

## Report template

```markdown
## Contrast audit: <scope> (<date>)
Standard: WCAG 2.2 AA. APCA Lc reported as advisory.

| Pair | Fg | Bg | Ratio | Needs | APCA Lc | Result | Fix |
|---|---|---|---|---|---|---|---|
| Muted text on raised surface | #8a8f98 | #f9fafb | 3.21 | 4.5 | 58 | FAIL | `--text-muted` -> #5f6672 (5.9:1) |

### Non-color cues
- <component>: <problem> -> <cue added>

### Not checked
- <text on user-uploaded images, third-party widgets, PDFs>
```

Related: build or rework a whole palette with `$color-systems`; full WCAG page audits
beyond color with `$wcag-accessibility-audit`.
