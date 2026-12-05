"""Topic proposer: scans the Obsidian vault and proposes 3 LinkedIn post topics.

Sources (confirmed from vault exploration 2026-06-16):
  - 00_Inbox/Capture_YYYYMMDD_HHMMSS_untagged.md  — raw idea captures
  - 30_Daily/Context Log - YYYY-MM-DD.md           — daily learnings + tracked interests
  - 40_Profile/Career Stories.md                   — STAR-format career stories
  - 10_Projects/Obsidian Brain Bot.md              — agent architecture insights

Uses Claude Haiku for fast, cheap synthesis of topics from gathered context.
"""
import json
import os
import re
from datetime import datetime, timedelta

import anthropic
from dotenv import load_dotenv

from .obsidian_client import ObsidianClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

HAIKU_MODEL = "claude-haiku-4-5-20251001"

# Notes to always include regardless of search results
ALWAYS_INCLUDE = [
    "40_Profile/Career Stories.md",
    "10_Projects/Obsidian Brain Bot.md",
]

# Searches that cover different content angles
SEARCH_QUERIES = [
    "recent insight learning experience decision",
    "problem solution built architecture",
    "agent career product opinion",
]

PROPOSER_SYSTEM = """You are analysing an Obsidian knowledge vault to propose 3 LinkedIn post topics.

Each topic must:
- Come from a real experience, decision, or learning found in the notes
- Be specific and concrete (not vague thought leadership)
- Have enough substance for a 200-300 word post
- Resonate with a technical/product/PM audience

Return ONLY a JSON array of exactly 3 objects — no other text:
[
  {
    "title": "Short compelling post title (max 10 words)",
    "rationale": "One sentence: why this makes a compelling post",
    "source_note": "vault-relative path of the source note, e.g. 40_Profile/Career Stories.md"
  }
]"""


def _is_recent(filename: str, days: int = 7) -> bool:
    cutoff = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
    m = re.search(r"Capture_(\d{8})", filename)
    if m:
        return m.group(1) >= cutoff
    m = re.search(r"(\d{4}-\d{2}-\d{2})", filename)
    if m:
        return m.group(1).replace("-", "") >= cutoff
    return False


def _extract_context(result: dict) -> str:
    matches = result.get("matches", [])
    return matches[0].get("context", "") if matches else ""


def propose_topics() -> list[dict]:
    """Search the vault and return 3 topic dicts: {title, rationale, source_note}."""
    obs = ObsidianClient()

    # Gather results from multiple search angles
    seen_files: set[str] = set()
    ranked: list[dict] = []

    for query in SEARCH_QUERIES:
        for r in obs.search(query, context_length=500):
            fname = r.get("filename", "")
            if fname and fname not in seen_files:
                seen_files.add(fname)
                ranked.append(r)

    # Sort: recent notes first, then by search score
    ranked.sort(key=lambda r: (not _is_recent(r.get("filename", "")), -r.get("score", 0)))

    # Read full content of top results (up to 6)
    context_parts: list[str] = []
    for r in ranked[:6]:
        fname = r["filename"]
        content = obs.read(fname)
        if content:
            context_parts.append(f"=== {fname} ===\n{content[:2000]}")

    # Graph-expand: follow wikilinks 2 hops from top results
    seed_contents = [obs.read(r["filename"]) for r in ranked[:3] if r.get("filename")]
    seed_contents = [c for c in seed_contents if c]
    if seed_contents:
        expanded = obs.traverse_graph(seed_contents, depth=2)
        for extra in expanded[len(seed_contents):]:
            context_parts.append(f"=== (linked note) ===\n{extra[:1000]}")

    # Always include high-value sources
    included = set(r["filename"] for r in ranked[:6])
    for path in ALWAYS_INCLUDE:
        if path not in included:
            content = obs.read(path)
            if content:
                context_parts.append(f"=== {path} ===\n{content[:2500]}")

    vault_context = "\n\n".join(context_parts)

    ai = anthropic.Anthropic()
    resp = ai.messages.create(
        model=HAIKU_MODEL,
        max_tokens=600,
        system=PROPOSER_SYSTEM,
        messages=[{"role": "user", "content": f"Vault content:\n\n{vault_context}"}],
    )

    raw = resp.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        raw = raw.rsplit("```", 1)[0].strip()
    if not raw:
        raise ValueError(f"Haiku returned empty response (stop_reason={resp.stop_reason})")
    return json.loads(raw)
