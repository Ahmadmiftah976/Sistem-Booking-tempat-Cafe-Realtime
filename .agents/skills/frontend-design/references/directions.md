# Direction recipes

Ten starting directions. Each is a coherent bundle; take one whole, then change one axis
to make it the project's own. Fonts are free (Google Fonts unless marked Fontshare).
OKLCH values are starting points; verify contrast after any change.

## How to choose

| Product category default | Directions with useful tension |
|---|---|
| B2B SaaS (blue, rounded, gradient) | Swiss timetable, Lab notebook, Index catalog |
| Developer tools (dark, neon, mono) | Print manual, Lab notebook, Quiet luxury |
| Consumer finance (trust blue) | Quiet luxury, Editorial magazine, Civic signage |
| Creative portfolio (big serif, black) | Index catalog, Risograph zine, Brutalist utility |
| Health and wellness (pastel, soft) | Civic signage, Editorial magazine, Botanical field guide |
| AI products (purple glow) | Print manual, Swiss timetable, Botanical field guide |

## 1. Swiss timetable

- Fits: logistics, scheduling, infrastructure, anything with times and numbers.
- Type: Schibsted Grotesk or Hanken Grotesk at heavy weights for display; same family
  for text; tabular numerals everywhere.
- Color: white `oklch(0.99 0 0)`, near-black ink, one signal color (yellow
  `oklch(0.88 0.17 95)` as a background band, never as text on white).
- Layout: strict 12-column grid, flush-left, hairline rules between rows, big numerals
  as section markers.
- Motion: rows slide in 8 px with 40 ms stagger; clocks and counters tick.
- Signature: a departure-board style table showing real product data.
- Fails when the content has no structure to tabulate.

## 2. Lab notebook

- Fits: research tools, analytics, scientific or data-heavy products.
- Type: Newsreader or Source Serif 4 for display and body; IBM Plex Mono for labels.
- Color: warm paper `oklch(0.97 0.012 85)`, graphite `oklch(0.25 0.015 60)`, oxide
  accent `oklch(0.58 0.17 35)`; faint graph grid via repeating linear gradients at 4%.
- Layout: main column plus margin column for annotations and figure captions.
- Motion: annotations draw in (SVG stroke-dashoffset) when their target enters view.
- Signature: hand-placed margin notes with leader lines pointing at product UI.
- Fails when overused on marketing claims; annotations must say something specific.

## 3. Editorial magazine

- Fits: content products, publishers, consumer brands with a story.
- Type: Instrument Serif or Fraunces (use its SOFT and WONK axes sparingly) for display
  at 6–9rem; a neutral grotesk for text; drop caps on long reads.
- Color: off-white, deep ink, one seasonal accent; photography carries the color.
- Layout: varied column counts per section, pull quotes breaking the grid, full-bleed
  photo spreads, captions in small caps.
- Motion: almost none; slow image fades. Restraint is the point.
- Signature: a cover-style hero with masthead lockup over a single photograph.
- Fails without strong photography.

## 4. Print manual

- Fits: developer tools, CLIs, hardware, APIs.
- Type: Martian Mono or JetBrains Mono for headings, a plain grotesk for prose.
- Color: light mode first, cream or pale gray paper, black ink, one safety orange
  `oklch(0.70 0.19 45)` for warnings and the main action.
- Layout: numbered sections (1.0, 1.1), figure numbers, specification tables, boxed
  callouts with thick left rules.
- Motion: terminal output types in once in the hero; everything else static.
- Signature: a real command and its real output, typeset like a figure.
- Fails if the product cannot show actual output.

## 5. Index catalog

- Fits: portfolios, marketplaces, changelogs, directories.
- Type: one grotesk at two sizes only (huge and small), plus mono for metadata.
- Color: monochrome with a hover color that appears only on interaction.
- Layout: long indexed list rows (number, title, category, year) with image preview
  following the cursor on hover; no cards.
- Motion: preview image follows pointer with a 120 ms ease; rows underline on hover.
- Signature: the list itself; density as luxury.
- Fails on touch if hover previews are the only way to see images; add thumbnails below
  768 px.

## 6. Quiet luxury

- Fits: premium consumer, fintech, hospitality.
- Type: a high-contrast serif (Gloock, DM Serif Display) at modest sizes; generous
  tracking on small caps; light text weights.
- Color: tinted dark `oklch(0.20 0.015 70)` or warm stone light, metallic-feeling accent
  via a narrow chroma range (`oklch(0.75 0.06 80)`), no saturated colors.
- Layout: lots of empty space, narrow centered column for copy, large single images.
- Motion: slow (700–900 ms) fades and gentle parallax under 20 px.
- Signature: one oversized product detail photograph.
- Fails when crammed; if there are more than five sections, choose another direction.

## 7. Civic signage

- Fits: health, government-adjacent, transit, education, accessibility-first products.
- Type: Atkinson Hyperlegible or Public Sans, large sizes, bold weights.
- Color: high-contrast pairs (deep green `oklch(0.40 0.09 160)` on white, white on
  green), plus a single wayfinding yellow; color always paired with a shape or label.
- Layout: big tap targets, numbered steps, pictograms, strong section dividers.
- Motion: minimal; focus states are thick and obvious.
- Signature: wayfinding-style step markers that guide the visitor through the page.
- Fails when the brand wants intimacy or exclusivity.

## 8. Risograph zine

- Fits: community, events, indie products, education for young audiences.
- Type: Bricolage Grotesque or Unbounded display, a friendly grotesk for text.
- Color: two or three spot inks (fluorescent pink `oklch(0.68 0.22 355)`, blue
  `oklch(0.50 0.17 260)`) with `mix-blend-mode: multiply` overlaps and grain.
- Layout: rotated stickers, misregistered offsets (2–4 px), collage imagery.
- Motion: stickers wobble on hover (rotate 2 to 3 degrees); nothing slides.
- Signature: duotone photography in the spot inks.
- Fails for enterprise trust or dense information.

## 9. Brutalist utility

- Fits: tools for experts, internal products, art-adjacent brands.
- Type: system mono or Space Mono, default-looking sizes on purpose, underlined links.
- Color: browser-default palette re-tuned (pure white, black, link blue), one alarm red.
- Layout: visible borders on everything, tables, no rounding, no shadows.
- Motion: none, or instant state changes.
- Signature: raw honesty; showing structure as decoration.
- Fails when it is an excuse for poor hierarchy; type scale and spacing still matter.

## 10. Botanical field guide

- Fits: sustainability, food, wellness, AI products wanting warmth.
- Type: Young Serif or Literata for display, a humanist sans for text, italic captions.
- Color: muted greens and ochres (`oklch(0.55 0.07 140)`, `oklch(0.78 0.10 85)`) on
  unbleached paper; illustrations in a single line weight.
- Layout: specimen plates: item, label, Latin-style descriptor, measurement.
- Motion: illustrations draw on scroll once; leaves of content unfold, not slide.
- Signature: product features presented as labeled specimens.
- Fails if illustrations are clip art; commission or hand-author them as SVG.

## Making it the project's own

Change exactly one axis of the recipe: swap the accent hue for the brand hue, flip to
dark, or move the signature move to a different section. Changing three axes at once
usually lands back at generic.
