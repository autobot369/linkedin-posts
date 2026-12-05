"""Visual Planner — Haiku call between post selection and designer execution.

Takes the chosen post content + user-selected visual type and produces a
type-specific plan (concept + detail) that the designer agent executes.

Keeping this separate from the designer means Sonnet gets a clean, targeted
brief rather than re-deriving the plan from raw post text.
"""
import json
import os

import anthropic
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

HAIKU_MODEL = "claude-haiku-4-5-20251001"

_SYSTEM = """\
You are a visual content planner for LinkedIn posts.
Given the post text and the chosen visual format, produce a precise actionable spec.

Rules:
- Use actual content from the post — no placeholder text like "insert metric here"
- Be specific: name the exact concepts, data points, or quotes to display
- Keep detail tight — the designer reads this literally and executes it as written
- Output ONLY valid JSON, no markdown fences, no commentary
"""

_TYPE_INSTRUCTIONS = {
    "pdf_carousel": """\
Plan a PDF carousel of 6–10 slides. Each slide = one idea.

Output:
- concept: one-line summary of what the carousel teaches
- detail: numbered slide list. For each slide:
    Slide N — [Title, max 8 words]
    Content: [What goes on this slide — 1-2 sentences of actual content from the post]
    Visual: [SVG element type if needed, or "text only"]

  Slide 1 = hook (the post's opening statement, bold and visual)
  Last slide = CTA question from the post only, nothing else""",

    "infographic": """\
Plan a single 1080×1080 infographic. ONE insight, not a summary of the whole post.
Pick the single most visual-worthy idea — the one that a chart or diagram explains
better than words. Ignore the rest.

Strict limits:
- Maximum 3 visual sections/elements (background + headline + one diagram)
- Each section: one bold label + one data point or one short phrase — nothing more
- No text blocks or paragraphs — labels only
- 50% of the canvas must be negative space

Output:
- concept: one-line summary of the single insight being visualised
- detail: precise layout:
    Structure: [one of: comparison bars / flow arrows / 2-circle Venn / simple timeline / single stat callout]
    Primary headline: [8 words max]
    Elements: [list max 3 elements with label text only — e.g. "Bar A: 'State-in-prompt'" "Bar B: 'Typed state object'"]
    SVG: [specific shapes — e.g. "2 horizontal bars, label left, value right"]""",

    "hook_image": """\
Plan a single typography-only hook image. No data, no SVG, no diagrams — pure bold text.

Output:
- concept: the exact statement made visual
- detail: specify exactly:
    Headline text: [copy the exact Line 1 or Line 2 from the post — verbatim, no paraphrase]
    Secondary line: [Line 2 if it fits, or empty]
    Mood: [dark / light / vivid — and a specific colour direction e.g. "deep navy background"]
    Type treatment: [e.g. "oversized single line, centered" or "two lines, left-aligned"]""",
}


def plan_visual(
    post_content: str,
    visual_type: str,
    angle: str = "",
    improvement: str = "",
    prev_plan: dict = None,
) -> dict:
    """Generate a type-specific visual plan using Haiku.

    Args:
        post_content: The full text of the chosen post.
        visual_type:  One of pdf_carousel / infographic / hook_image.
        angle:        Post angle (contrarian take / personal story / etc.)
        improvement:  Optional user instruction to improve on a previous version.
        prev_plan:    Previous {"concept", "detail"} to improve on (if any).

    Returns:
        {"concept": "...", "detail": "...", "_usage": {...}}
    """
    if visual_type == "none":
        return {"concept": "", "detail": ""}

    instruction = _TYPE_INSTRUCTIONS.get(visual_type, "")
    if not instruction:
        return {"concept": visual_type, "detail": ""}

    prev_section = ""
    if prev_plan and improvement:
        prev_section = (
            f"\nPrevious version plan:\n"
            f"  Concept: {prev_plan.get('concept', '')}\n"
            f"  Detail: {prev_plan.get('detail', '')}\n\n"
            f"Improvement instruction from user: {improvement}\n"
            f"Apply the improvement — keep what worked, change what was criticised.\n"
        )
    elif improvement:
        prev_section = f"\nImprovement instruction: {improvement}\n"

    user_msg = (
        f"Post content:\n{post_content}\n\n"
        f"Post angle: {angle}\n"
        f"{prev_section}\n"
        f"Visual format: {visual_type}\n\n"
        f"{instruction}\n\n"
        'Output JSON: {"concept": "...", "detail": "..."}'
    )

    ai = anthropic.Anthropic()
    resp = ai.messages.create(
        model=HAIKU_MODEL,
        max_tokens=1500,
        system=_SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
    )

    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        raw = raw.rsplit("```", 1)[0].strip()

    result = json.loads(raw)
    return {
        "concept": result.get("concept", ""),
        "detail": result.get("detail", ""),
        "_usage": {
            "model": HAIKU_MODEL,
            "input_tokens": resp.usage.input_tokens,
            "output_tokens": resp.usage.output_tokens,
        },
    }
