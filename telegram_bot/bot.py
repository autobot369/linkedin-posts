"""Run the LinkedIn flow as a standalone Telegram bot.

    python -m telegram_bot.bot

Needs TELEGRAM_BOT_TOKEN and TELEGRAM_OWNER_ID in .env. The bot answers only that one user.
Optional: LINKEDIN_REMINDER_AT=09:00 (and LINKEDIN_UTC_OFFSET=8) sends a daily nudge.
"""
import datetime
import logging
import os
import sys

from dotenv import load_dotenv
from telegram.ext import Application, ContextTypes, filters

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from telegram_bot import linkedin_flow as flow  # noqa: E402  (after load_dotenv)

logging.basicConfig(format="%(asctime)s  %(levelname)s  %(message)s", level=logging.INFO)
log = logging.getLogger("linkedin-bot")


def _reminder_time():
    raw = os.environ.get("LINKEDIN_REMINDER_AT", "").strip()
    if not raw:
        return None
    hour, minute = (int(x) for x in raw.split(":"))
    offset = int(os.environ.get("LINKEDIN_UTC_OFFSET", "0"))
    return datetime.time(hour, minute, tzinfo=datetime.timezone(datetime.timedelta(hours=offset)))


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    owner = os.environ.get("TELEGRAM_OWNER_ID", "").strip()
    if not token or not owner.isdigit():
        sys.exit(
            "Set TELEGRAM_BOT_TOKEN (from @BotFather) and TELEGRAM_OWNER_ID (your numeric Telegram "
            "user id) in .env. The bot refuses to start without an owner."
        )
    owner_id = int(owner)

    app = Application.builder().token(token).build()
    flow.register(app, filters.User(user_id=owner_id))

    at = _reminder_time()
    if at is not None:
        if app.job_queue is None:
            log.warning("Reminder requested but job-queue is missing: pip install 'python-telegram-bot[job-queue]'")
        else:
            async def remind(context: ContextTypes.DEFAULT_TYPE):
                await context.bot.send_message(
                    chat_id=owner_id,
                    text="💼 Reminder: write and schedule your LinkedIn post today. Send /linkedin to start.",
                )

            app.job_queue.run_daily(remind, time=at)
            log.info("Daily reminder at %s", at.isoformat())

    log.info("LinkedIn bot running for owner %s", owner_id)
    app.run_polling()


if __name__ == "__main__":
    main()
