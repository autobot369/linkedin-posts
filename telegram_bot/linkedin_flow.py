"""Telegram front-end for the LinkedIn post generator.

Extracted from the author's running bot. It drives the same pipeline as ``cli.py``:

    /linkedin  ->  post text  ->  format (1-4)  ->  theme  ->  plan -> design -> render
                   ->  PDF / image back in the chat  ->  PR in the posts repo

All conversation state lives in ``state.json`` (see ``linkedin_post_gen/state.py``), so a bot
restart does not lose a half-finished post.

Two ways to use it:

* standalone:  ``python -m telegram_bot.bot``
* inside a bigger bot:  call ``register(app, owner_filter)``, or call ``await route_text(update,
  context)`` from your own text handler. It returns True when it consumed the message.

Nothing here ever posts to LinkedIn. You copy the text and the image yourself.
"""
import asyncio
import io
import logging

from telegram import InputMediaPhoto, Update
from telegram.error import BadRequest
from telegram.ext import CommandHandler, ContextTypes, MessageHandler, filters

from linkedin_post_gen import (
    attach_visual,
    plan_visual,
    run_designer_agent,
    run_linkedin_agent,
    save_draft,
    stitch_pdf,
)
from linkedin_post_gen.git_publisher import publish_as_pr
from linkedin_post_gen.state import LinkedInState

log = logging.getLogger(__name__)

linkedin_state = LinkedInState()

# Optional hook: called with the vault folder once a post has been generated,
# e.g. to add a "review and publish" task to your own task list.
ON_PUBLISHED = None

TELEGRAM_MAX_LEN = 4096

HELP_TEXT = (
    "*LinkedIn post generator*\n\n"
    "`/linkedin` - then send your post text\n"
    "`/linkedin <text>` - use this text as the post\n\n"
    "Then pick a format (1 carousel, 2 infographic, 3 hook image, 4 none) and optionally "
    "describe a theme.\n\n"
    "After a result: `retry`, `retry fresh`, `retry hook_image`, or `retry make the font bigger`."
)


# ── Telegram helpers ──────────────────────────────────────────────────────────

async def safe_reply(message, text: str, parse_mode: str = None):
    """reply_text, falling back to plain text if Markdown entities are unbalanced."""
    try:
        await message.reply_text(text, parse_mode=parse_mode)
    except BadRequest:
        await message.reply_text(text)


def _split_chunks(text: str, max_len: int = TELEGRAM_MAX_LEN):
    """Split text into chunks at line boundaries, each within max_len."""
    chunks = []
    remaining = text
    while remaining:
        if len(remaining) <= max_len:
            chunks.append(remaining)
            break
        split_at = remaining.rfind("\n", 0, max_len)
        if split_at <= 0:
            split_at = max_len
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip("\n")
    return chunks


async def safe_reply_long(message, text: str, parse_mode: str = None):
    """safe_reply, splitting into several messages if text exceeds Telegram's limit."""
    if len(text) <= TELEGRAM_MAX_LEN:
        await safe_reply(message, text, parse_mode=parse_mode)
        return
    for chunk in _split_chunks(text):
        await safe_reply(message, chunk, parse_mode=parse_mode)


# ── LinkedIn content generation ───────────────────────────────────────────────────
_MEDIA_TYPES = {
    "1": "pdf_carousel",
    "2": "infographic",
    "3": "hook_image",
    "4": "none",
}

_MEDIA_LABELS = {
    "pdf_carousel": "PDF Carousel (6–10 slides)",
    "infographic":  "Infographic (chart/flow/data)",
    "hook_image":   "Hook image (bold callout)",
    "none":         "No media",
}


async def _send_post_variations(message, posts: list, hashtags: list = None):
    """Send the 3 post variations message."""
    div = "━" * 34
    msg = "✍️ *3 post variations — pick one:*\n\n"
    for i, p in enumerate(posts, 1):
        angle_label = p.get("angle", f"variation {i}").title()
        msg += f"{div}\n*{i} · {angle_label}*\n{div}\n{p['content']}\n\n"

    if hashtags:
        msg += f"🏷 {' '.join(hashtags)}\n"
    msg += (
        "\nReply *1* / *2* / *3* to pick a post (you'll choose the format next)\n"
        "Reply *1 no visual* to save text only · *skip* to skip"
    )
    await safe_reply_long(message, msg, parse_mode="Markdown")


async def _run_linkedin_agent_and_send(update: Update, topic: dict):
    """Call the LinkedIn Expert Agent and deliver Pass 1 results. Returns True on success."""
    await update.message.reply_text(
        f"✍️ Writing 3 variations for: *{topic['title']}*…", parse_mode="Markdown"
    )
    try:
        result = run_linkedin_agent(topic)
    except Exception:
        log.exception("LinkedIn Expert Agent failed")
        await update.message.reply_text("⚠️ Generation failed — try again.")
        return False

    posts = result["posts"]
    hashtags = result.get("hashtags", [])
    linkedin_state.set_posts_pending(topic, posts, hashtags)
    await _send_post_variations(update.message, posts, hashtags)
    return True


async def handle_linkedin_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE, choice: str):
    """Pass 1 — topic selected from proposal list. Run agent, send 3 variations."""
    if choice == "skip":
        linkedin_state.clear()
        await safe_reply(update.message, "Skipped.")
        return
    try:
        topic = linkedin_state.get_topic(int(choice))
    except (IndexError, ValueError):
        await safe_reply(update.message, f"⚠️ Invalid choice '{choice}'.")
        return

    linkedin_state.clear()
    await _run_linkedin_agent_and_send(update, topic)


async def handle_linkedin_pass2(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """Post variation selected → ask user which of the 4 media formats to produce."""
    text_lower = text.lower().strip()

    if text_lower == "skip":
        linkedin_state.clear_posts_pending()
        await safe_reply(update.message, "Skipped.")
        return

    parts = text_lower.split(None, 1)
    try:
        choice = int(parts[0])
    except ValueError:
        await safe_reply(update.message, "⚠️ Reply 1, 2, or 3 to pick a post.")
        return

    no_visual = len(parts) > 1 and "no visual" in parts[1]

    pending  = linkedin_state.get_posts_pending()
    posts    = pending.get("posts", [])
    topic    = pending.get("topic", {})
    hashtags = pending.get("hashtags", [])

    if not (1 <= choice <= len(posts)):
        await safe_reply(update.message, f"⚠️ Invalid choice — pick 1–{len(posts)}.")
        return

    selected = posts[choice - 1]
    angle    = selected.get("angle", "")

    linkedin_state.clear_posts_pending()

    if no_visual:
        linkedin_state.set_media_pending(topic, selected, angle, hashtags)
        await _run_linkedin_design_and_deliver(update, context, "none")
        return

    linkedin_state.set_media_pending(topic, selected, angle, hashtags)

    msg = (
        "🎨 *Which format?*\n\n"
        "*1* — PDF Carousel (6–10 slides)\n"
        "*2* — Infographic (chart/flow/data)\n"
        "*3* — Hook image (bold callout, info in post text)\n"
        "*4* — No media"
    )
    await safe_reply(update.message, msg, parse_mode="Markdown")


async def handle_linkedin_media_choice(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """Media format chosen → run designer and deliver."""
    choice = text.strip()
    if choice not in _MEDIA_TYPES:
        await safe_reply(update.message, "⚠️ Reply 1, 2, 3, or 4.")
        return
    visual_type = _MEDIA_TYPES[choice]
    await _run_linkedin_design_and_deliver(update, context, visual_type)


async def handle_linkedin_retry(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """Retry last generation with optional type change or improvement instruction."""
    last = linkedin_state.get_last_generated()
    if not last:
        await safe_reply(update.message, "⚠️ No previous generation to retry.")
        return

    text_stripped = text.strip()
    lower = text_stripped.lower()

    # "retry fresh" — force a new random layout+palette, no previous plan carried forward
    _words = text_stripped.split(None, 1)
    if len(_words) > 1 and _words[1].strip().lower() == "fresh":
        linkedin_state.set_media_pending(
            last.get("topic", {}),
            last.get("post", {}),
            last.get("angle", ""),
            last.get("hashtags", []),
        )
        await _run_linkedin_design_and_deliver(
            update, context,
            last.get("visual_type", "infographic"),
            improvement="",
            prev_plan=None,
        )
        return

    new_type = None
    for type_key, type_name in [
        ("pdf_carousel", "pdf_carousel"), ("carousel", "pdf_carousel"),
        ("infographic", "infographic"), ("info", "infographic"),
        ("hook", "hook_image"), ("hook_image", "hook_image"),
        ("none", "none"),
    ]:
        if type_key in lower:
            new_type = type_name
            break

    improvement = ""
    words = text_stripped.split(None, 1)
    if len(words) > 1:
        remainder = words[1]
        for type_key in ["pdf_carousel", "carousel", "infographic", "info", "hook_image", "hook"]:
            if remainder.lower().startswith(type_key):
                remainder = remainder[len(type_key):].strip()
                break
        improvement = remainder.lstrip("- :").strip()

    visual_type = new_type or last.get("visual_type", "infographic")
    prev_plan   = last.get("visual") if not new_type else None

    linkedin_state.set_media_pending(
        last.get("topic", {}),
        last.get("post", {}),
        last.get("angle", ""),
        last.get("hashtags", []),
    )
    await _run_linkedin_design_and_deliver(
        update, context, visual_type,
        improvement=improvement,
        prev_plan=prev_plan,
    )


async def _run_linkedin_design_and_deliver(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    visual_type: str,
    improvement: str = "",
    prev_plan: dict = None,
):
    """Design + render + publish + deliver for a chosen post and visual type."""
    pending      = linkedin_state.get_media_pending()
    topic        = pending.get("topic", {})
    post         = pending.get("post", {})
    angle        = pending.get("angle", "")
    hashtags     = pending.get("hashtags", [])
    post_content = post.get("content", "")

    visual = {"type": visual_type, "concept": "", "detail": ""}
    if visual_type != "none":
        await update.message.reply_text(f"📋 Planning {_MEDIA_LABELS.get(visual_type, visual_type)}…")
        try:
            plan = await asyncio.to_thread(
                plan_visual, post_content, visual_type, angle, improvement, prev_plan
            )
            visual["concept"] = plan.get("concept", "")
            visual["detail"]  = plan.get("detail", "")
            p_usage = plan.get("_usage", {})
            if p_usage:
                log.info("Planner usage: %s", p_usage)
            plan_preview = visual["concept"]
            if plan_preview:
                await update.message.reply_text(f"📐 _{plan_preview}_", parse_mode="Markdown")
        except Exception:
            log.exception("Visual planner failed — proceeding without plan")
            visual["detail"] = ""

    await update.message.reply_text("💾 Saving draft to vault…")
    try:
        vault_folder = save_draft(post_content, topic, angle, visual_type)
    except Exception:
        log.exception("vault save_draft failed")
        await update.message.reply_text("⚠️ Vault save failed — check logs.")
        linkedin_state.clear_media_pending()
        return

    visual_html = None
    if visual_type != "none":
        await update.message.reply_text(
            f"🎨 Generating {_MEDIA_LABELS.get(visual_type, visual_type)} (Sonnet)…"
        )
        try:
            visual_html, d_usage = run_designer_agent(post_content, visual, improvement=improvement)
            if visual_html:
                attach_visual(vault_folder, visual_html)
            log.info("Designer Agent usage: %s", d_usage)
        except Exception:
            log.exception("Designer Agent failed")
            await update.message.reply_text(
                "⚠️ Visual generation failed — text post saved, PR will have no visual."
            )
            visual_type = "none"
            visual_html = None

    images: list[bytes] = []
    if visual_html and visual_type != "none":
        await update.message.reply_text("📸 Rendering images…")
        try:
            from linkedin_post_gen.image_renderer import render_visual
            images = await render_visual(visual_html, visual_type)
        except Exception:
            log.exception("Image render failed")
            await update.message.reply_text(
                "⚠️ Image render failed — visual.html saved to vault, open manually."
            )
            images = []

    pr_url = None
    try:
        pr_url = await asyncio.to_thread(
            publish_as_pr,
            post_content,
            angle,
            topic,
            visual_type,
            visual.get("concept", ""),
            visual_html,
        )
    except Exception:
        log.exception("git publish_as_pr failed")

    linkedin_state.clear_media_pending()
    if ON_PUBLISHED:
        ON_PUBLISHED(vault_folder)

    if images:
        if visual_type == "pdf_carousel":
            try:
                pdf_bytes = stitch_pdf(images)
                await context.bot.send_document(
                    chat_id=update.effective_chat.id,
                    document=io.BytesIO(pdf_bytes),
                    filename="linkedin-carousel.pdf",
                )
            except Exception:
                log.exception("PDF stitch/send failed — falling back to album")
                media_group = [InputMediaPhoto(media=io.BytesIO(img)) for img in images]
                await context.bot.send_media_group(
                    chat_id=update.effective_chat.id, media=media_group
                )
        else:
            await update.message.reply_photo(photo=io.BytesIO(images[0]))

    await update.message.reply_text(post_content)

    if hashtags:
        await update.message.reply_text(" ".join(hashtags))

    linkedin_state.set_last_generated({
        "post":        post,
        "angle":       angle,
        "topic":       topic,
        "hashtags":    hashtags,
        "visual_type": visual_type,
        "visual":      visual,
    })

    summary = f"📁 `{vault_folder}`"
    if pr_url:
        summary += f"\n🔗 {pr_url}"
    summary += (
        "\n\nCopy text · copy tags · save image(s) · schedule 🚀"
        "\n_Reply_ `retry` _for a new layout/palette · `retry fresh` to reshuffle completely"
        " · `retry hook_image` to switch type · `retry make the font bigger` to tweak._"
    )
    await safe_reply(update.message, summary, parse_mode="Markdown")


# ── LinkedIn direct-text flow handlers ───────────────────────────────────────────

async def handle_linkedin_direct_post_text(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """S1 — received user's post text. Save it, ask for format."""
    if text.strip().lower() == "skip":
        linkedin_state.clear_waiting_direct_post()
        await safe_reply(update.message, "Cancelled.")
        return
    linkedin_state.clear_waiting_direct_post()
    linkedin_state.set_waiting_direct_media(text)
    msg = (
        "🎨 *Which content format do you want?*\n\n"
        "*1* — PDF Carousel (6–10 slides)\n"
        "*2* — Infographic (chart/flow/data)\n"
        "*3* — Hook image (bold callout)\n"
        "*4* — No media (text post only)"
    )
    await safe_reply(update.message, msg, parse_mode="Markdown")


async def handle_linkedin_direct_media_pick(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """S2 — format chosen. If visual, ask for theme; if none, go straight to generate."""
    t = text.strip()
    if t == "skip":
        linkedin_state.clear_waiting_direct_media()
        await safe_reply(update.message, "Cancelled.")
        return
    if t not in _MEDIA_TYPES:
        await safe_reply(update.message, "⚠️ Reply 1, 2, 3, or 4 — or *skip* to cancel.", parse_mode="Markdown")
        return

    data = linkedin_state.get_waiting_direct_media()
    post_text  = data["post_text"]
    media_type = _MEDIA_TYPES[t]

    linkedin_state.clear_waiting_direct_media()
    linkedin_state.set_waiting_direct_theme(post_text, media_type)

    if media_type == "none":
        await _handle_linkedin_direct_generate(update, context, "")
        return

    await safe_reply(
        update.message,
        "🖌 Describe the theme and template for the visual (colours, style, tone) — or reply *default* to use the post's tone.",
        parse_mode="Markdown",
    )


async def handle_linkedin_direct_theme(update: Update, context: ContextTypes.DEFAULT_TYPE, text: str):
    """S3 — theme received. Generate."""
    t = text.strip()
    if t.lower() == "skip":
        linkedin_state.clear_waiting_direct_theme()
        await safe_reply(update.message, "Cancelled.")
        return
    theme = "" if t.lower() == "default" else t
    await _handle_linkedin_direct_generate(update, context, theme)


async def _handle_linkedin_direct_generate(update: Update, context: ContextTypes.DEFAULT_TYPE, theme: str):
    """Build media_pending from the direct-flow state and hand off to the shared pipeline."""
    data       = linkedin_state.get_waiting_direct_theme()
    post_text  = data["post_text"]
    media_type = data["media_type"]

    topic = {"title": "(direct post)", "rationale": "User-supplied post text", "source_note": ""}
    post  = {"content": post_text, "angle": "direct"}

    linkedin_state.clear_waiting_direct_theme()
    linkedin_state.set_media_pending(topic, post, "direct", [])
    await _run_linkedin_design_and_deliver(update, context, media_type, improvement=theme)


async def linkedin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """/linkedin — direct content generator.

    /linkedin          → S1: enter waiting-for-post-text mode
    /linkedin <text>   → treat text as exact post, skip to media format pick
    """
    parts = update.message.text.split(None, 1)
    post_text = parts[1].strip() if len(parts) > 1 else ""

    if post_text:
        # Text is the exact post — skip generation, go straight to media format pick
        linkedin_state.set_waiting_direct_media(post_text)
        msg = (
            "🎨 *Which content format do you want?*\n\n"
            "*1* — PDF Carousel (6–10 slides)\n"
            "*2* — Infographic (chart/flow/data)\n"
            "*3* — Hook image (bold callout)\n"
            "*4* — No media (text post only)"
        )
        await safe_reply(update.message, msg, parse_mode="Markdown")
        return

    linkedin_state.set_waiting_direct_post()
    await safe_reply(update.message, "📝 Send me your LinkedIn post text.")


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await safe_reply(update.message, HELP_TEXT, parse_mode="Markdown")


async def route_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Route a plain text message to the right step of the flow.

    Returns True if the message belonged to the LinkedIn flow, False otherwise.
    The order of the checks matters and mirrors the original bot.
    """
    text = update.message.text or ""
    st = linkedin_state

    # Direct flow: waiting for the post text
    if st.has_waiting_direct_post():
        await handle_linkedin_direct_post_text(update, context, text)
        return True

    # Direct flow: waiting for the format pick
    if st.has_waiting_direct_media():
        t = text.strip()
        if t in ("1", "2", "3", "4", "skip"):
            await handle_linkedin_direct_media_pick(update, context, t)
        else:
            await safe_reply(
                update.message,
                "⚠️ Reply 1, 2, 3, or 4 — or *skip* to cancel.",
                parse_mode="Markdown",
            )
        return True

    # Direct flow: waiting for the theme
    if st.has_waiting_direct_theme():
        await handle_linkedin_direct_theme(update, context, text)
        return True

    # Topic chosen from a proposal list (CLI `propose`)
    if st.has_pending_proposal() and text.strip() in ("1", "2", "3", "skip"):
        await handle_linkedin_confirmation(update, context, text.strip())
        return True

    # One of the 3 written variations picked, then asks for the format
    if st.has_posts_pending():
        t = text.strip().lower()
        if t in ("1", "2", "3", "skip") or any(t.startswith(f"{n} ") for n in ("1", "2", "3")):
            await handle_linkedin_pass2(update, context, text.strip())
            return True

    # Format chosen after a variation pick: design and deliver
    if st.has_media_pending() and text.strip() in ("1", "2", "3", "4"):
        await handle_linkedin_media_choice(update, context, text.strip())
        return True

    # Regenerate the last visual
    if st.has_last_generated() and text.strip().lower().startswith("retry"):
        await handle_linkedin_retry(update, context, text.strip())
        return True

    return False


def register(app, owner_filter=None):
    """Attach the /linkedin command and the reply router to a telegram Application.

    owner_filter: e.g. ``filters.User(user_id=123456789)``. Pass one. Anyone can find and
    message a bot, so an unfiltered bot would let strangers spend your API credits.
    """
    app.add_handler(CommandHandler("linkedin", linkedin_cmd, filters=owner_filter))
    app.add_handler(CommandHandler(["start", "help"], help_cmd, filters=owner_filter))

    text_filter = filters.TEXT & ~filters.COMMAND
    if owner_filter is not None:
        text_filter = text_filter & owner_filter

    async def _on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await route_text(update, context):
            await safe_reply(update.message, "Send /linkedin to start a post.")

    app.add_handler(MessageHandler(text_filter, _on_text))
