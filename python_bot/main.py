"""Run the bot. From project root: python -m python_bot or python -m python_bot.main. Set TELEGRAM_BOT_TOKEN or BOT_TOKEN in .env."""

import logging
import sys
from pathlib import Path

# Allow running as python python_bot/main.py (no package context)
if __package__ is None:
    _root = Path(__file__).resolve().parent.parent
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))
    __package__ = "python_bot"

from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

from .config import BOT_TOKEN
from .handlers import start, bible_verse_cmd, onegin_verse_cmd, callback, message

# Log to console so you see when the bot receives updates and when handlers run
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logging.getLogger("telegram").setLevel(logging.WARNING)  # reduce telegram lib noise
logger = logging.getLogger(__name__)


async def log_update(update: object, _: object) -> None:
    """Log every incoming update (so you see activity in the terminal)."""
    if hasattr(update, "message") and update.message and getattr(update.message, "text", None):
        logger.info("Received: %s", update.message.text[:50] if update.message.text else "(empty)")
    elif hasattr(update, "callback_query") and update.callback_query:
        logger.info("Callback: %s", (update.callback_query.data or "")[:40])


def main() -> None:
    # Immediate output so you see the process started (in case logging is buffered)
    print("Bot process started.", flush=True)
    if not BOT_TOKEN:
        print("ERROR: Set TELEGRAM_BOT_TOKEN or BOT_TOKEN in .env (in project root)", flush=True)
        raise SystemExit(1)
    logger.info("Starting bot (token present, %s chars)", len(BOT_TOKEN))

    async def post_init(application: Application) -> None:
        """Verify token, ensure no webhook, log bot username. On timeout/network error, continue anyway."""
        try:
            await application.bot.delete_webhook(drop_pending_updates=True)
            me = await application.bot.get_me()
            logger.info("Bot connected as @%s", me.username)
            print("Bot connected as @%s. Send /start in Telegram." % me.username, flush=True)
        except Exception as e:
            logger.warning("Startup check failed (network/timeout?): %s. Continuing anyway.", e)
            print(
                "WARNING: Could not reach Telegram (%s). Check internet/VPN/proxy. Polling anyway..."
                % type(e).__name__,
                flush=True,
            )

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .connect_timeout(30.0)
        .read_timeout(30.0)
        .get_updates_connect_timeout(30.0)
        .get_updates_read_timeout(30.0)
        .post_init(post_init)
        .build()
    )
    # Log all updates first so we see if anything is received
    app.add_handler(MessageHandler(filters.ALL, log_update), group=-1)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bible_verse", bible_verse_cmd))
    app.add_handler(CommandHandler("onegin_verse", onegin_verse_cmd))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message))
    logger.info("Polling for updates...")
    print("Polling for updates... (send /start in Telegram)", flush=True)
    app.run_polling()


if __name__ == "__main__":
    main()
