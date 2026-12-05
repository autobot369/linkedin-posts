"""LinkedIn writing agent.

Receives a confirmed topic, pre-loads the Voice & Tone Guide from the vault,
then runs a Claude Sonnet agent with a single search_vault tool. The agent
searches for supporting context, then writes the post embodying the author's voice.

Typical flow: 2 turns (search once → write). Max 4 turns safety guard.
"""
import json
import os

import anthropic
from dotenv import load_dotenv

from .obsidian_client import ObsidianClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

SONNET_MODEL = "claude-sonnet-4-6"
VOICE_GUIDE_PATH = "40_Profile/Voice & Tone Guide.md"
MAX_TURNS = 4

DEFAULT_PERSONA = """\
- Direct and precise. No fluff, no buzzwords, no corporate-speak.
- Technical but accessible — explain complex things with concrete, named examples.
- First-person. Share what you built, decided, or learned — not what you "achieved".
- Specific over generic: real tool names, real problems, real outcomes.
- Short paragraphs. White space is intentional. The reader skims on mobile.
- End with a genuine question or honest observation. Never a CTA.
- Tone: a senior engineer/PM reflecting on their work, not performing for an audience.\
"""

WRITER_SYSTEM_TEMPLATE = """\
You are writing a LinkedIn post that embodies this author's personal voice exactly.

AUTHOR VOICE:
{voice}

You have one tool: search_vault. Use it to pull supporting context from the vault
before you write. Search for anything related to the topic — examples, anecdotes,
decisions, or lessons that make the post concrete and specific.

When you are ready, output ONLY valid JSON — no markdown fences, no other text:
{{"hook": "opening line or two that grabs without clickbait",
  "body": "3-5 short paragraphs — the substance of the post",
  "closing": "a genuine question or honest observation to end on",
  "hashtags": ["tag1", "tag2", "tag3"],
  "preview": "first 150 chars of the hook"}}\
"""

SEARCH_TOOL = {
    "name": "search_vault",
    "description": (
        "Search the Obsidian vault for notes related to the topic. "
        "Returns matching note excerpts. Use to find supporting examples, "
        "context, decisions, or anecdotes before writing the post."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search terms"}
        },
        "required": ["query"],
    },
}


def _extract_voice(raw: str) -> str:
    """Strip frontmatter and empty lines from Voice & Tone Guide. Return '' if too thin."""
    if not raw:
        return ""
    lines, in_fm, fm_count = [], False, 0
    for line in raw.splitlines():
        if line.strip() == "---":
            fm_count += 1
            in_fm = fm_count < 2
            continue
        if in_fm:
            continue
        if line.strip() in ("", "-"):
            continue
        lines.append(line)
    result = "\n".join(lines).strip()
    return result if len(result) > 60 else ""


def generate_post(topic: dict) -> dict:
    """Run the writing agent and return a post dict.

    Args:
        topic: {title, source_note, rationale} from proposer or state.

    Returns:
        {hook, body, closing, hashtags, preview}
    """
    obs = ObsidianClient()

    # Pre-load voice guide — injected into system prompt, not a tool call
    voice_raw = obs.read(VOICE_GUIDE_PATH)
    voice = _extract_voice(voice_raw) or DEFAULT_PERSONA

    system = WRITER_SYSTEM_TEMPLATE.format(voice=voice)
    messages = [
        {
            "role": "user",
            "content": (
                f"Topic: {topic['title']}\n"
                f"Source note: {topic.get('source_note', 'general vault')}\n"
                f"Why this topic: {topic.get('rationale', '')}\n\n"
                "Search the vault for supporting context, then write the post."
            ),
        }
    ]

    ai = anthropic.Anthropic()

    for _ in range(MAX_TURNS):
        resp = ai.messages.create(
            model=SONNET_MODEL,
            max_tokens=1500,
            system=system,
            tools=[SEARCH_TOOL],
            messages=messages,
        )
        messages.append({"role": "assistant", "content": resp.content})

        if resp.stop_reason == "end_turn":
            text = next(b.text for b in resp.content if hasattr(b, "text"))
            # Strip accidental markdown fences if present
            text = text.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
            return json.loads(text)

        # Execute search tool calls and loop back
        tool_results = []
        for block in resp.content:
            if block.type != "tool_use" or block.name != "search_vault":
                continue
            hits = obs.search(block.input["query"], context_length=400)
            lines = []
            for h in hits[:5]:
                fname = h.get("filename", "")
                matches = h.get("matches", [])
                ctx = matches[0].get("context", "") if matches else ""
                lines.append(f"[{fname}]\n{ctx}")
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": "\n\n".join(lines) or "No results found.",
                }
            )

        if tool_results:
            messages.append({"role": "user", "content": tool_results})

    raise RuntimeError("LinkedIn writer agent did not reach end_turn within MAX_TURNS")
