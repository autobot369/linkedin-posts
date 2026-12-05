"""Save generated post and visual to the Obsidian vault via REST API.

Storage layout:
  50_Content/linkedin/YYYY-MM-DD_{slug}/post.md
  50_Content/linkedin/YYYY-MM-DD_{slug}/visual.html  (optional)

Two-phase writes match the 2-pass bot flow:
  save_draft()    — Pass 1 approval: writes post.md, returns folder path
  attach_visual() — Pass 2 done:     writes visual.html into existing folder
"""
import os
import re
from datetime import datetime, timedelta

from dotenv import load_dotenv

from .obsidian_client import ObsidianClient

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:40].strip("-")


def _next_publish_date() -> str:
    """Return nearest upcoming Mon / Wed / Fri as YYYY-MM-DD."""
    today = datetime.now()
    publish_days = {0, 2, 4}
    for i in range(1, 8):
        candidate = today + timedelta(days=i)
        if candidate.weekday() in publish_days:
            return candidate.strftime("%Y-%m-%d")
    return (today + timedelta(days=1)).strftime("%Y-%m-%d")


def save_draft(
    post_content: str,
    topic: dict,
    angle: str,
    visual_type: str,
) -> str:
    """Write post.md to the vault. Returns vault-relative folder path.

    Args:
        post_content: Raw post text (no frontmatter).
        topic:        {title, rationale, source_note} from proposer.
        angle:        e.g. "contrarian take"
        visual_type:  e.g. "carousel" — recorded in frontmatter for reference.
    """
    obs = ObsidianClient()
    date_str = datetime.now().strftime("%Y-%m-%d")
    hook = post_content.splitlines()[0][:50].strip()
    slug = _slugify(hook)
    folder = f"50_Content/linkedin/{date_str}_{slug}"
    publish_date = _next_publish_date()

    post_md = (
        "---\n"
        "type: linkedin-post\n"
        "status: draft\n"
        f"angle: {angle}\n"
        f"topic: \"{topic.get('title', '')}\"\n"
        f"source_note: {topic.get('source_note', '')}\n"
        f"visual_type: {visual_type}\n"
        f"publish_date: {publish_date}\n"
        f"created: {date_str}\n"
        "---\n\n"
        f"{post_content}\n"
    )

    obs.write(f"{folder}/post.md", post_md)
    return folder


def attach_visual(folder: str, html: str) -> None:
    """Write visual.html into an existing vault folder.

    Args:
        folder: Vault-relative folder path returned by save_draft().
        html:   Complete HTML string from run_designer_agent().
    """
    obs = ObsidianClient()
    obs.write(f"{folder}/visual.html", html)
