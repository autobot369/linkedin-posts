"""Offline smoke test of telegram_bot.linkedin_flow.

Fake Telegram updates; the AI, vault and git steps are stubbed, so nothing is called or spent.

    python tests/smoke_telegram_flow.py
"""
import asyncio
import glob
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)
os.chdir(tempfile.mkdtemp())  # nothing may be written next to the repo

import linkedin_post_gen.image_renderer as renderer  # noqa: E402
from linkedin_post_gen.state import LinkedInState  # noqa: E402
from telegram_bot import linkedin_flow as flow  # noqa: E402

PNGS = [open(p, "rb").read() for p in sorted(glob.glob(os.path.join(REPO, "examples", "carousel", "slide_[12].png")))]
calls = []


class Msg:
    def __init__(self, text):
        self.text = text
        self.out = []

    async def reply_text(self, text, parse_mode=None):
        self.out.append(("text", text))

    async def reply_photo(self, photo):
        self.out.append(("photo", len(photo.getvalue())))


class Bot:
    def __init__(self):
        self.out = []

    async def send_document(self, chat_id, document, filename):
        self.out.append(("document", filename, len(document.getvalue())))

    async def send_media_group(self, chat_id, media):
        self.out.append(("album", len(media)))


class Ctx:
    def __init__(self):
        self.bot = Bot()


class Upd:
    def __init__(self, text):
        self.message = Msg(text)
        self.effective_chat = type("C", (), {"id": 1})()


# stubs: no network, no vault, no git
flow.linkedin_state = LinkedInState(os.path.join(tempfile.mkdtemp(), "state.json"))
flow.plan_visual = lambda *a, **k: (calls.append(("plan", a[1], a[3])) or {"concept": "A test concept", "detail": "d"})
flow.run_designer_agent = lambda post, visual, improvement="": (calls.append(("design", visual["type"], improvement)) or ("<html id='linkedin-card'></html>", {}))
flow.save_draft = lambda *a, **k: "50_Content/linkedin/2026-12-06_test"
flow.attach_visual = lambda *a, **k: None
flow.publish_as_pr = lambda *a, **k: (calls.append(("pr", a[3])) or "https://example.invalid/pr/1")
published = []
flow.ON_PUBLISHED = published.append


async def fake_render(html, vtype):
    return list(PNGS) if vtype == "pdf_carousel" else PNGS[:1]


renderer.render_visual = fake_render


async def say(text, ctx, cmd=False):
    u = Upd(text)
    if cmd:
        await flow.linkedin_cmd(u, ctx)
        handled = True
    else:
        handled = await flow.route_text(u, ctx)
    return handled, u.message.out


def first_text(out):
    return out[0][1] if out and out[0][0] == "text" else out


async def main():
    ctx = Ctx()
    ok = True

    def check(name, cond, detail=""):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if not cond else ""))

    # a stranger's text is not ours
    h, out = await say("hello there", ctx)
    check("unrelated text is not handled", h is False)

    # hook image path
    h, out = await say("/linkedin", ctx, cmd=True)
    check("/linkedin asks for the post text", "Send me your LinkedIn post text" in first_text(out))
    h, out = await say("My post body. #x", ctx)
    check("post text -> asks format", h and "Which content format" in first_text(out))
    h, out = await say("banana", ctx)
    check("bad format reply is rejected", h and "Reply 1, 2, 3, or 4" in first_text(out))
    h, out = await say("3", ctx)
    check("format 3 -> asks theme", h and "theme" in first_text(out).lower())
    h, out = await say("default", ctx)
    kinds = [o[0] for o in out]
    check("hook image delivered as a photo", "photo" in kinds, out)
    check("post text sent back", any(o == ("text", "My post body. #x") for o in out))
    check("PR link shown", any("example.invalid/pr/1" in str(o) for o in out))
    check("visual type was hook_image", ("design", "hook_image", "") in calls, calls)
    check("ON_PUBLISHED hook called", published == ["50_Content/linkedin/2026-12-06_test"], published)

    # retry with an instruction
    h, out = await say("retry make the font bigger", ctx)
    check("retry passes the instruction to the designer", ("design", "hook_image", "make the font bigger") in calls, calls)
    h, out = await say("retry carousel", ctx)
    check("retry carousel switches type", ("design", "pdf_carousel", "") in calls, calls)
    check("carousel sent as PDF", any(o[0] == "document" and o[1] == "linkedin-carousel.pdf" for o in ctx.bot.out), ctx.bot.out)

    # /linkedin <text> shortcut, no media
    h, out = await say("/linkedin Shortcut text", ctx, cmd=True)
    check("/linkedin <text> skips to format", "Which content format" in first_text(out))
    h, out = await say("4", ctx)
    check("format 4 (no media) completes", h and any(o == ("text", "Shortcut text") for o in out), out)
    check("no designer call for 'none'", ("design", "none", "") not in calls)

    # cancel
    await say("/linkedin", ctx, cmd=True)
    h, out = await say("skip", ctx)
    check("skip cancels", "Cancelled" in first_text(out))
    h, out = await say("1", ctx)
    check("after cancel, '1' is not ours", h is False)

    print("\nALL PASS" if ok else "\nSOME FAILED")
    sys.exit(0 if ok else 1)


asyncio.run(main())
