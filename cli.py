#!/usr/bin/env python3
"""Standalone CLI for testing and dry-running the linkedin-post-gen pipeline.

Subcommands
-----------
propose
    Scan vault, print 3 topic options.  Requires Obsidian running.

agent  --topic "..."  [--rationale "..."]  [--source "vault/path.md"]  [--no-vault]
    Run LinkedIn Expert Agent (Haiku) for a topic.
    --no-vault   skip Obsidian reads (Stage 1 dry run, no Obsidian needed).
    Saves: test_output/pass1.json

design  --pass1 test_output/pass1.json  --pick N
    Run Designer Agent (Sonnet) for post N from pass1.json.
    Saves: test_output/visual.html
    Sanity-checks: #linkedin-card present, carousel JS contract met.

render  --html test_output/visual.html  --type carousel|infographic|poster
    Render HTML to PNG(s) via Playwright.
    Saves: test_output/slide_1.png  (+ slide_2.png … for carousels)
    Opens first image automatically.

publish  --pass1 test_output/pass1.json  --pick N  [--html test_output/visual.html]
         --repo PATH  [--dry-run]
    Write files + git commit (+ push + PR if not --dry-run).

generate  --topic "..."  [--source "..."]  [--rationale "..."]
    Legacy: generate + save post for a given topic (original CLI).

full
    Interactive: propose → pick topic → agent → pick post → design → render.
"""
import argparse
import asyncio
import json
import os
import sys

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

sys.path.insert(0, os.path.dirname(__file__))

from linkedin_post_gen import (
    propose_topics,
    run_linkedin_agent,
    run_designer_agent,
    render_visual,
    stitch_pdf,
    save_draft,
    attach_visual,
)
from linkedin_post_gen.git_publisher import CONTENT_REPO, publish_as_pr

OUT = os.path.join(os.path.dirname(__file__), "test_output")


# Sonnet 4.6 pricing (per million tokens)
_PRICES = {
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-haiku-4-5-20251001": {"input": 0.80, "output": 4.00},
}

# ── helpers ───────────────────────────────────────────────────────────────────

def _open_file(path: str) -> None:
    """Open a file with the OS default viewer (Windows only; a no-op elsewhere)."""
    if hasattr(os, "startfile"):
        os.startfile(os.path.abspath(path))


def _ensure_out():
    os.makedirs(OUT, exist_ok=True)


def _print_usage(label: str, usage: dict):
    model   = usage.get("model", "")
    inp     = usage.get("input_tokens", 0)
    out     = usage.get("output_tokens", 0)
    prices  = _PRICES.get(model, {"input": 0, "output": 0})
    cost    = (inp * prices["input"] + out * prices["output"]) / 1_000_000
    print(f"[$$]  {label}: {inp} in / {out} out  =  ${cost:.4f}")


def _print_pass1(result: dict):
    for i, p in enumerate(result["posts"], 1):
        body = p["content"]
        preview = body[:220] + ("..." if len(body) > 220 else "")
        print(f"\n{'-'*60}")
        print(f"  Post {i} - {p['angle'].upper()}")
        print(f"{'-'*60}")
        print(preview)
    v = result["visual"]
    print(f"\n{'-'*60}")
    print(f"  Visual: {v['type']}  -  {v['concept']}")
    if v.get("detail"):
        print(f"  Detail: {v['detail']}")
    tags = result.get("hashtags", [])
    if tags:
        print(f"  Tags  : {' '.join(tags)}")
    print(f"{'-'*60}\n")


# ── subcommands ───────────────────────────────────────────────────────────────

def cmd_propose(_args):
    print("Searching vault for topic ideas…\n")
    topics = propose_topics()
    for i, t in enumerate(topics, 1):
        print(f"{i}. {t['title']}")
        print(f"   Why:    {t['rationale']}")
        print(f"   Source: {t['source_note']}")
        print()
    return topics


def cmd_agent(args):
    topic = {
        "title": args.topic,
        "rationale": args.rationale or "dry-run test",
        "source_note": args.source or "",
    }
    vault_note = "(skipped — --no-vault)" if args.no_vault else "(reading from Obsidian)"
    print(f"LinkedIn Expert Agent (Sonnet)")
    print(f"Topic  : {topic['title']}")
    print(f"Vault  : {vault_note}\n")

    result = run_linkedin_agent(topic, skip_vault=args.no_vault)

    _ensure_out()
    out_path = os.path.join(OUT, "pass1.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"topic": topic, "result": result}, f, indent=2, ensure_ascii=False)

    _print_pass1(result)
    if result.get("_usage"):
        _print_usage("Agent", result["_usage"])
    print(f"[OK]  Saved -> {out_path}")
    return result


def cmd_design(args):
    with open(args.pass1, encoding="utf-8") as f:
        data = json.load(f)

    posts = data["result"]["posts"]
    visual = data["result"]["visual"]
    idx = args.pick - 1

    if not (0 <= idx < len(posts)):
        print(f"[WARN]  --pick must be 1-{len(posts)}")
        sys.exit(1)

    post = posts[idx]
    print(f"Designer Agent (Sonnet)")
    print(f"Post   : {args.pick} - {post['angle']}")
    print(f"Visual : {visual['type']} - {visual['concept']}\n")

    html, usage = run_designer_agent(post["content"], visual)

    if html is None:
        print("[OK]  Visual type is 'none' — no HTML generated.")
        return None

    _ensure_out()
    out_path = os.path.join(OUT, "visual.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    _print_usage("Designer", usage)

    # ── Sanity checks ─────────────────────────────────────────────────────────
    has_card     = 'id="linkedin-card"' in html
    has_reset    = "overflow: hidden" in html or "overflow:hidden" in html
    is_carousel  = visual["type"] == "pdf_carousel"
    has_slides   = 'data-slide=' in html          if is_carousel else True
    has_count    = "slideCount"   in html          if is_carousel else True
    has_fn       = "showSlide"    in html          if is_carousel else True

    print(f"{'[OK]' if has_card  else '[FAIL]'}  #linkedin-card present")
    print(f"{'[OK]' if has_reset else '[WARN]'}  overflow:hidden on root")
    if is_carousel:
        print(f"{'[OK]' if has_slides else '[FAIL]'}  data-slide attributes")
        print(f"{'[OK]' if has_count  else '[FAIL]'}  slideCount variable")
        print(f"{'[OK]' if has_fn     else '[FAIL]'}  showSlide() function")

    if not has_card:
        print("\n[WARN]  #linkedin-card missing -- render step will likely fail.")

    print(f"\n[OK]  Saved -> {out_path}")
    return html


def cmd_render(args):
    with open(args.html, encoding="utf-8") as f:
        html = f.read()

    print(f"Playwright renderer")
    print(f"Type   : {args.type}")
    print(f"Source : {args.html}\n")

    images = asyncio.run(render_visual(html, args.type))

    _ensure_out()
    saved = []
    for i, img_bytes in enumerate(images, 1):
        path = os.path.join(OUT, f"slide_{i}.png")
        with open(path, "wb") as f:
            f.write(img_bytes)
        saved.append(path)
        print(f"[OK]  slide_{i}.png  ({len(img_bytes) // 1024} KB)")

    if args.type == "pdf_carousel" and len(images) > 1:
        pdf_bytes = stitch_pdf(images)
        pdf_path = os.path.join(OUT, "carousel.pdf")
        with open(pdf_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"[OK]  carousel.pdf  ({len(pdf_bytes) // 1024} KB)")

    if saved:
        print(f"\nOpening {saved[0]} ...")
        _open_file(saved[0])

    return images


def cmd_publish(args):
    with open(args.pass1, encoding="utf-8") as f:
        data = json.load(f)

    posts  = data["result"]["posts"]
    visual = data["result"]["visual"]
    topic  = data["topic"]
    post   = posts[args.pick - 1]

    html = None
    if args.html:
        with open(args.html, encoding="utf-8") as f:
            html = f.read()

    mode = "DRY RUN" if args.dry_run else "LIVE"
    print(f"Git publisher ({mode})")
    print(f"Post   : {args.pick} · {post['angle']}")
    print(f"Repo   : {args.repo}\n")

    out = publish_as_pr(
        post["content"], post["angle"], topic,
        visual["type"], visual.get("concept", ""), html,
        repo_path=args.repo,
        dry_run=args.dry_run,
    )
    # encode for Windows console (cp1252 doesn't cover all Unicode)
    print(out.encode("ascii", errors="replace").decode("ascii"))


def cmd_generate(args):
    """Legacy single-topic generate (original CLI behaviour)."""
    from linkedin_post_gen import save_draft, attach_visual
    topic = {
        "title": args.topic,
        "source_note": getattr(args, "source", "") or "",
        "rationale": getattr(args, "rationale", "") or "User-specified topic",
    }
    print(f"Generating post: {topic['title']}\n")
    result  = run_linkedin_agent(topic)
    post    = result["posts"][0]
    visual  = result["visual"]
    html, d_usage = run_designer_agent(post["content"], visual)
    folder  = save_draft(post["content"], topic, post["angle"], visual["type"])
    attach_visual(folder, html)
    print(f"Saved to vault : {folder}")
    print(f"Preview        : {post['content'][:150]}\n")


def cmd_full(_args):
    """Interactive end-to-end flow."""
    topics = cmd_propose(_args)
    choice = input("Pick a topic (1/2/3) or 'skip': ").strip()
    if choice.lower() == "skip":
        print("Skipped.")
        return

    try:
        topic = topics[int(choice) - 1]
    except (ValueError, IndexError):
        print(f"Invalid choice '{choice}'.")
        return

    # Agent
    print()
    result = run_linkedin_agent(topic)
    _print_pass1(result)

    post_choice = input("Pick a post (1/2/3) or 'skip': ").strip()
    if post_choice.lower() == "skip":
        print("Skipped.")
        return

    try:
        post = result["posts"][int(post_choice) - 1]
    except (ValueError, IndexError):
        print(f"Invalid choice '{post_choice}'.")
        return

    visual = result["visual"]
    if result.get("_usage"):
        _print_usage("Agent", result["_usage"])
    print(f"\nDesigning {visual['type']} visual…")
    html, d_usage = run_designer_agent(post["content"], visual)
    _print_usage("Designer", d_usage)

    _ensure_out()
    html_path = os.path.join(OUT, "visual.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK]  HTML saved -> {html_path}")

    print(f"\nRendering images...")
    images = asyncio.run(render_visual(html, visual["type"]))
    for i, img_bytes in enumerate(images, 1):
        path = os.path.join(OUT, f"slide_{i}.png")
        with open(path, "wb") as f:
            f.write(img_bytes)
        print(f"[OK]  slide_{i}.png  ({len(img_bytes) // 1024} KB)")

    if images:
        _open_file(os.path.join(OUT, "slide_1.png"))

    print(f"\n--- Post (copy-paste ready) ---\n{post['content']}")


# ── entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="LinkedIn Post Generator — test & dry-run CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # propose
    sub.add_parser("propose", help="Propose 3 topics from vault (Obsidian required)")

    # agent
    p_agent = sub.add_parser("agent", help="Run LinkedIn Expert Agent for a topic")
    p_agent.add_argument("--topic",    required=True, help="Topic title")
    p_agent.add_argument("--rationale", default="", help="Why this topic")
    p_agent.add_argument("--source",   default="", help="Vault note path")
    p_agent.add_argument("--no-vault", action="store_true",
                         help="Skip Obsidian reads (no Obsidian needed)")

    # design
    p_design = sub.add_parser("design", help="Run Designer Agent on pass1.json output")
    p_design.add_argument("--pass1", default=os.path.join(OUT, "pass1.json"),
                          help="Path to pass1.json (default: test_output/pass1.json)")
    p_design.add_argument("--pick", type=int, default=1, help="Post number to use (1/2/3)")

    # render
    p_render = sub.add_parser("render", help="Render visual.html to PNG via Playwright")
    p_render.add_argument("--html", default=os.path.join(OUT, "visual.html"),
                          help="Path to HTML file (default: test_output/visual.html)")
    p_render.add_argument("--type", default="infographic",
                          choices=["pdf_carousel", "infographic", "hook_image", "none"],
                          help="Visual type (default: infographic)")

    # publish
    p_pub = sub.add_parser("publish", help="Commit + push PR (or dry run)")
    p_pub.add_argument("--pass1", default=os.path.join(OUT, "pass1.json"))
    p_pub.add_argument("--pick", type=int, default=1)
    p_pub.add_argument("--html", default=None, help="Path to visual.html (optional)")
    p_pub.add_argument("--repo", default=CONTENT_REPO,
                       help="Path to the git repo that stores posts (default: this repo, or $LINKEDIN_POSTS_REPO)")
    p_pub.add_argument("--dry-run", action="store_true",
                       help="Write files + commit locally, skip push + PR")

    # generate (legacy)
    p_gen = sub.add_parser("generate", help="Legacy: generate post for a topic")
    p_gen.add_argument("--topic",    required=True)
    p_gen.add_argument("--source",   default="")
    p_gen.add_argument("--rationale", default="")

    # full
    sub.add_parser("full", help="Interactive end-to-end flow")

    args = parser.parse_args()
    {
        "propose": cmd_propose,
        "agent":   cmd_agent,
        "design":  cmd_design,
        "render":  cmd_render,
        "publish": cmd_publish,
        "generate": cmd_generate,
        "full":    cmd_full,
    }[args.command](args)


if __name__ == "__main__":
    main()
