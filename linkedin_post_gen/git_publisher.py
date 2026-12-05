"""Git publisher — writes post files to a dedicated content repo and opens a PR.

Repo layout:
  linkedin-posts/
    posts/
      YYYY-MM-DD_{slug}/
        post.md       ← chosen post text with frontmatter
        visual.html   ← generated HTML (absent if no visual)
        meta.json     ← topic, angle, visual_type, publish_date

Branch:   post/YYYY-MM-DD-{slug}
PR title: [LinkedIn] {hook first 60 chars} — {visual_type} (YYYY-MM-DD)
"""
import datetime
import json
import os
import re
import subprocess

# Where generated posts are committed. Defaults to this repo; override with LINKEDIN_POSTS_REPO.
CONTENT_REPO = os.environ.get("LINKEDIN_POSTS_REPO") or os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)


def _slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text[:50].strip("-")


def _next_publish_date() -> str:
    """Return nearest upcoming Mon / Wed / Fri as YYYY-MM-DD."""
    today = datetime.date.today()
    publish_days = {0, 2, 4}
    for i in range(1, 8):
        candidate = today + datetime.timedelta(days=i)
        if candidate.weekday() in publish_days:
            return candidate.strftime("%Y-%m-%d")
    return (today + datetime.timedelta(days=1)).strftime("%Y-%m-%d")


def _run(cmd: list[str], cwd: str) -> str:
    result = subprocess.run(
        cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8"
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Command {' '.join(cmd)} failed:\n{result.stderr[:600]}"
        )
    return result.stdout.strip()


def publish_as_pr(
    post_content: str,
    angle: str,
    topic: dict,
    visual_type: str,
    visual_concept: str,
    visual_html: str | None,
    repo_path: str = CONTENT_REPO,
    dry_run: bool = False,
) -> str:
    """Write files, create branch, commit, push, open PR. Returns PR URL.

    If dry_run=True: writes files and commits locally but stops before
    git push and gh pr create. Returns a preview of what would be pushed.
    Useful for testing without a configured remote or gh CLI.


    Args:
        post_content:  Chosen post text (raw, no frontmatter).
        angle:         e.g. "contrarian take"
        topic:         {title, rationale, source_note} from proposer.
        visual_type:   "carousel" | "infographic" | "poster" | "screenshot" | "none"
        visual_concept: One-line visual description.
        visual_html:   Generated HTML string, or None if no visual.
        repo_path:     Absolute path to the linkedin-posts git repo.
    """
    date_str = datetime.date.today().strftime("%Y-%m-%d")
    publish_date = _next_publish_date()
    slug = _slugify(topic.get("title", "post"))
    folder_name = f"{date_str}_{slug}"
    branch = f"post/{date_str}-{slug}"
    folder_path = os.path.join(repo_path, "posts", folder_name)

    os.makedirs(folder_path, exist_ok=True)

    # ── post.md ───────────────────────────────────────────────────────────────
    hook = post_content.splitlines()[0][:80].strip()
    post_md = (
        "---\n"
        f"angle: {angle}\n"
        f"topic: \"{topic.get('title', '')}\"\n"
        f"source_note: {topic.get('source_note', '')}\n"
        f"visual_type: {visual_type}\n"
        f"publish_date: {publish_date}\n"
        f"generated: {date_str}\n"
        "---\n\n"
        f"{post_content}\n"
    )
    with open(os.path.join(folder_path, "post.md"), "w", encoding="utf-8") as f:
        f.write(post_md)

    # ── meta.json ─────────────────────────────────────────────────────────────
    meta = {
        "topic": topic.get("title", ""),
        "angle": angle,
        "visual_type": visual_type,
        "visual_concept": visual_concept,
        "source_note": topic.get("source_note", ""),
        "generated_date": date_str,
        "publish_date": publish_date,
    }
    with open(os.path.join(folder_path, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    # ── visual.html (optional) ─────────────────────────────────────────────────
    if visual_html:
        with open(os.path.join(folder_path, "visual.html"), "w", encoding="utf-8") as f:
            f.write(visual_html)

    # ── Git operations ─────────────────────────────────────────────────────────
    _run(["git", "checkout", "main"], cwd=repo_path)
    # Pull only if a remote is configured (skipped for local-only repos)
    remotes = subprocess.run(
        ["git", "remote"], cwd=repo_path, capture_output=True, text=True
    ).stdout.strip()
    if remotes:
        _run(["git", "pull", "origin", "main"], cwd=repo_path)
    _run(["git", "checkout", "-b", branch], cwd=repo_path)
    _run(["git", "add", os.path.join("posts", folder_name)], cwd=repo_path)
    _run(["git", "commit", "-m", f"post: {slug} [{angle}]"], cwd=repo_path)

    # ── PR ────────────────────────────────────────────────────────────────────
    pr_title = f"[LinkedIn] {hook} — {visual_type} ({date_str})"

    visual_line = (
        f"**Visual:** {visual_type} — \"{visual_concept}\""
        if visual_type != "none"
        else "**Visual:** none"
    )
    files_section = "- `post.md` — copy-paste ready"
    if visual_html:
        files_section += "\n- `visual.html` — open in browser → screenshot each slide"
    files_section += "\n- `meta.json` — metadata"

    pr_body = (
        "## Post preview\n"
        f"> {hook}\n\n"
        f"**Angle:** {angle}\n"
        f"{visual_line}\n"
        f"**Scheduled publish:** {publish_date}\n\n"
        "## Files\n"
        f"{files_section}\n\n"
        "🤖 Generated by linkedin-post-gen"
    )

    if dry_run:
        return (
            f"[DRY RUN — committed locally, not pushed]\n"
            f"Branch : {branch}\n"
            f"Folder : {folder_path}\n"
            f"PR title: {pr_title}\n\n"
            f"PR body:\n{pr_body}"
        )

    _run(["git", "push", "-u", "origin", branch], cwd=repo_path)
    pr_url = _run(
        [
            "gh", "pr", "create",
            "--title", pr_title,
            "--body", pr_body,
            "--head", branch,
            "--base", "main",
        ],
        cwd=repo_path,
    )
    return pr_url.strip()
