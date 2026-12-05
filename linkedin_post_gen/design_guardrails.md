# Design Guardrails — LinkedIn Visuals

These rules apply to every visual generated for LinkedIn content — carousels, infographics,
and hook images. They extend the core rules above. Non-negotiable.

━━━ 1. VISUAL HIERARCHY WITHIN EACH SLIDE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Maximum 3 text levels per slide:
  PRIMARY   — the headline: the single idea the slide communicates
  SECONDARY — one supporting point or sub-headline
  TERTIARY  — a label or caption only (never body copy)

Scale ratio between levels: minimum 1.5× at every step.
  Example: 80px (PRIMARY) → 52px (SECONDARY) → 36px (TERTIARY)
  Never place two font sizes within 8px of each other at the same hierarchy level.

Exactly ONE element at PRIMARY level per slide — nothing competes with the headline.
  If you feel the urge to make a second thing "almost as big", shrink it to SECONDARY.

Weight contrast must accompany scale contrast:
  PRIMARY   → font-weight 800–900 (black/extrabold)
  SECONDARY → font-weight 600–700 (semibold/bold)
  TERTIARY  → font-weight 400–500 (regular/medium)

If a slide has no clear PRIMARY element, PROMOTE the most important text and
REMOVE or DEMOTE everything else. A flat slide is always wrong.

━━━ 2. CLEANLINESS ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Minimum 10% margin on every edge — 108px at 1080px canvas width.
  Content must never reach within 108px of any edge. No exceptions.

Maximum 3 discrete content zones per slide.
  If you have 4 zones, merge the two weakest into one or remove one entirely.

Background must be a single color or a single linear gradient.
  Never two competing background treatments on the same slide
  (e.g., a color block AND a gradient AND a texture).

Minimum gap between any two content elements: 40px.
  At 2.8× phone scale this renders as ~14px — the minimum legible separation.
  Elements that touch or overlap always look like a mistake.

No element that serves zero communicative purpose.
  Decorative rules, empty shapes, ornamental borders, background sparkles — cut them.
  Every pixel either communicates something or is negative space.

Squint test: mentally blur the slide. There must be exactly ONE bright focal point.
  If two things compete for your eye, one of them is wrong.

━━━ 3. STYLE VARIATION DISCIPLINE (CAROUSEL-SPECIFIC) ━━━━━━━━━━━━━━━━━━━━━━━━

Within a single carousel, commit to ONE palette archetype.
  Do not switch mid-carousel. A dark-mode carousel must stay dark on every slide.
  A warm-paper carousel must stay warm on every slide.

Slide 1 (hook) may use a bolder, more dramatic treatment — but MUST share
  the exact same accent color as all other slides (same hex or hsl value).

The accent color must appear on EVERY slide in the carousel.
  It is the visual thread that makes the set feel designed, not assembled.
  A carousel where slides look like they came from different designers has failed.

Never apply a different background color family mid-carousel.
  Dark slides mixed with a light slide = incoherent. Choose one and commit.

Each carousel must feel like it was designed in one session by one designer.
  Before finishing, scan all slides together. Ask: does this look like a set?

━━━ 4. FONT VARIATION RULES ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Maximum 1 typeface family per design.
  Use Tailwind's default sans stack, or load ONE Google Font via CDN.
  Never mix two typeface families. Inter + Montserrat on the same slide = rejected.

Maximum 2 weights per slide: one for headlines, one for body/labels.
  Three weights on one slide creates visual noise, not hierarchy.

If using a heavy display weight (800+) for headlines:
  Body and labels MUST be 400 or 500 — never also heavy.
  Heavy headline + heavy body = the entire slide is shouting.

No italic text unless directly quoting a person verbatim.
  One italic line for a direct quote only. Never italic for emphasis or decoration.

No letter-spacing on body copy.
  Letter-spacing is only permitted on short uppercase labels (3 words maximum).
  Tracking body copy is a web-design habit that degrades legibility at phone scale.

Never use more than 2 distinct font sizes to express items at the same hierarchy level.
  If two bullets are both SECONDARY, they must be the same size.

━━━ 5. COLOR DISCIPLINE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Maximum 3 color values per slide: background + text + accent.
  White text on a dark background counts as "text" — it is not a third color.
  If you need a 4th color for "variety", use opacity or weight instead.

Accent color covers a maximum of 20% of the slide surface.
  It is a highlight, an underline, a data bar, a CTA — not a background fill.
  An accent that fills 50% of the slide is no longer an accent.

Text is ALWAYS white on dark backgrounds, near-black on light backgrounds.
  No grey text. No mid-tone text. No "subtle" muted colours.
  At 2.8× phone scale, grey text on dark disappears entirely.

Never introduce a 4th color "just for variety".
  If the design feels flat with 3 colors, the problem is layout or hierarchy — not color.
  Solve it with weight, scale, or negative space. Not another color.

Across a carousel, the accent color must be identical on every slide.
  Not "similar" — the exact same hex or hsl value.
  A carousel where the accent drifts from cobalt to royal blue to navy is broken.

━━━ 6. LAYOUT ARCHETYPE CATALOGUE ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Six named layouts are in rotation. When you receive a LAYOUT DIRECTIVE, implement
it exactly as described — do not default to full-bleed-centered out of habit.

  full-bleed-centered   — Solid/gradient bg, all text centered. 2 elements max.
  split-panel           — 50/50 horizontal split. Accent-color left, neutral right.
  typographic-anchor    — Enormous display type anchored to an edge. Type IS the visual.
  editorial-rule        — Horizontal rule divides header zone / body zone. Wide margin.
  stat-callout          — One giant number (60% canvas height), one 6-word label only.
  diagonal-sweep        — Diagonal color band creates two zones. Headline in upper zone.

The LAYOUT DIRECTIVE and PALETTE DIRECTIVE in your request are non-negotiable.
Implement them exactly. Do not creatively reinterpret or default to a simpler layout.
