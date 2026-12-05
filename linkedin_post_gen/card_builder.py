"""HTML visual card generator.

Produces a self-contained 1080x1080 Tailwind CSS HTML file for each LinkedIn post.
No build step — uses Tailwind CDN. Open in any browser to preview.

Layout:
  - Accent bar (top)
  - Hook text (large, bold)
  - 2-3 key points extracted from body
  - Footer: hashtags + author initial

Theme rotates randomly across 5 palettes on each call.
"""
import random
import re

# ── Theme variants ─────────────────────────────────────────────────────────────
_THEMES = [
    {
        "name": "dark-teal",
        "card_bg": "#111827",        # gray-900
        "accent": "#14B8A6",         # teal-500
        "accent_text": "#5EEAD4",    # teal-300
        "hook_text": "#F9FAFB",      # white
        "body_text": "#D1D5DB",      # gray-300
        "footer_bg": "#1F2937",      # gray-800
        "footer_text": "#9CA3AF",    # gray-400
    },
    {
        "name": "crimson-black",
        "card_bg": "#0F0F0F",
        "accent": "#DC2626",         # red-600
        "accent_text": "#F87171",    # red-400
        "hook_text": "#FFFFFF",
        "body_text": "#E5E7EB",
        "footer_bg": "#1A0000",
        "footer_text": "#9CA3AF",
    },
    {
        "name": "amber-charcoal",
        "card_bg": "#1C1917",        # stone-900
        "accent": "#D97706",         # amber-600
        "accent_text": "#FCD34D",    # amber-300
        "hook_text": "#FEF3C7",      # amber-50
        "body_text": "#D6D3D1",      # stone-300
        "footer_bg": "#292524",      # stone-800
        "footer_text": "#A8A29E",    # stone-400
    },
    {
        "name": "forest-ink",
        "card_bg": "#052E16",        # green-950
        "accent": "#86EFAC",         # green-300
        "accent_text": "#4ADE80",    # green-400
        "hook_text": "#F0FDF4",      # green-50
        "body_text": "#BBF7D0",      # green-200
        "footer_bg": "#14532D",      # green-900
        "footer_text": "#6EE7B7",    # emerald-300
    },
    {
        "name": "electric-navy",
        "card_bg": "#0F172A",        # slate-900
        "accent": "#818CF8",         # indigo-400
        "accent_text": "#A5B4FC",    # indigo-300
        "hook_text": "#E0E7FF",      # indigo-100
        "body_text": "#CBD5E1",      # slate-300
        "footer_bg": "#1E293B",      # slate-800
        "footer_text": "#94A3B8",    # slate-400
    },
]


def generate_card(post: dict) -> str:
    """Return a self-contained HTML string for the post visual card."""
    theme = random.choice(_THEMES)

    hook = post.get("hook", "")
    body = post.get("body", "")
    hashtags_raw = post.get("hashtags", [])
    hashtags = " ".join(f"#{t.lstrip('#')}" for t in hashtags_raw[:3])

    key_points = _extract_key_points(body)
    points_html = "\n".join(
        f'      <li class="flex items-start gap-3">'
        f'<span style="color:{theme["accent_text"]}" class="text-2xl leading-snug mt-0.5">▸</span>'
        f'<span class="leading-snug" style="color:{theme["body_text"]}">{_esc(kp)}</span></li>'
        for kp in key_points
    )

    return f"""\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://cdn.tailwindcss.com"></script>
<title>LinkedIn Card</title>
<style>
  body {{
    margin: 0;
    background: #e5e7eb;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100vh;
    font-family: ui-sans-serif, system-ui, sans-serif;
  }}
  .card {{
    width: 1080px;
    height: 1080px;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
</style>
</head>
<body>
<div class="card" style="background:{theme['card_bg']}">

  <!-- Accent bar -->
  <div class="h-3 flex-shrink-0" style="background:{theme['accent']}"></div>

  <!-- Label row -->
  <div class="flex items-center gap-3 px-14 pt-10 pb-4 flex-shrink-0">
    <div class="h-px w-10" style="background:{theme['accent']}"></div>
    <span class="text-lg font-semibold tracking-widest uppercase" style="color:{theme['accent_text']}">LinkedIn</span>
  </div>

  <!-- Hook -->
  <div class="px-14 flex-shrink-0">
    <p class="text-5xl font-bold leading-tight" style="color:{theme['hook_text']}">{_esc(hook[:180])}</p>
  </div>

  <!-- Key points -->
  <div class="px-14 mt-10 flex-1 overflow-hidden">
    <ul class="space-y-5 text-2xl">
{points_html}
    </ul>
  </div>

  <!-- Footer -->
  <div class="px-14 py-8 flex items-center justify-between flex-shrink-0" style="background:{theme['footer_bg']}">
    <span class="text-xl font-medium" style="color:{theme['footer_text']}">{_esc(hashtags)}</span>
    <div class="flex items-center gap-3">
      <div class="w-11 h-11 rounded-full flex items-center justify-center" style="background:{theme['accent']}">
        <span class="font-bold text-xl" style="color:{theme['hook_text']}">S</span>
      </div>
      <span class="text-xl font-semibold" style="color:{theme['hook_text']}">Shiv</span>
    </div>
  </div>

</div>
</body>
</html>"""


def _extract_key_points(body: str, max_points: int = 3) -> list[str]:
    """Extract up to max_points first sentences from body paragraphs."""
    paragraphs = [p.strip() for p in re.split(r"\n\n+", body) if p.strip()]
    points = []
    for p in paragraphs[:max_points]:
        # Take up to first sentence
        m = re.match(r"^(.+?[.!?])\s", p + " ")
        sentence = m.group(1) if m else p
        sentence = sentence[:110]
        if len(sentence) > 10:
            points.append(sentence)
    return points


def _esc(text: str) -> str:
    return (
        text
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
