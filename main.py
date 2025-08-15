import os
import logging
from telegram.constants import ParseMode
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from handlers.start import start_handler, unlock_callback
from handlers.lang import lang_handler, lang_callback
from handlers.link import link_command, link_message, deactivate_callback
from utils.localization import Localization
from utils.link_manager import LinkManager
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("BOT_TOKEN") or os.getenv("TOKEN")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS","").split(","))) if os.getenv("ADMIN_IDS") else []
CHANNEL_URL = os.getenv("CHANNEL_URL","")
CHANNEL_USERNAME = os.getenv("CHANNEL_USERNAME","")  # e.g. @channelusername
CHANNEL_ID = os.getenv("CHANNEL_ID")  # optional numeric id for channel
PORT = int(os.getenv("PORT","10000"))
WEBHOOK_BASE = os.getenv("WEBHOOK_BASE","")

if not TOKEN:
    logger.error("BOT_TOKEN not set in environment.")
if not WEBHOOK_BASE:
    logger.warning("WEBHOOK_BASE not set; webhook may fail to register automatically.")

# Shared managers
here = os.path.dirname(__file__)
localization = Localization(os.path.join(here, "texts"))
link_manager = LinkManager(os.path.join(here, "data", "posts.json"))
USERS_FILE = os.path.join(here, "data", "users.json")

def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

async def post_init(app):
    if WEBHOOK_BASE:
        webhook_url = WEBHOOK_BASE.rstrip("/") + "/webhook"
        await app.bot.set_webhook(webhook_url)
        logger.info(f"Webhook set to {webhook_url}")
    else:
        logger.warning("WEBHOOK_BASE not defined; skipping automatic webhook set.")

def main():
    app = Application.builder().token(TOKEN).build()

    # store shared objects
    app.bot_data["ADMIN_IDS"] = ADMIN_IDS
    app.bot_data["CHANNEL_URL"] = CHANNEL_URL
    app.bot_data["CHANNEL_USERNAME"] = CHANNEL_USERNAME
    app.bot_data["CHANNEL_ID"] = CHANNEL_ID
    app.bot_data["LOCALIZATION"] = localization
    app.bot_data["LINK_MANAGER"] = link_manager
    app.bot_data["USERS_FILE"] = USERS_FILE
    app.bot_data["AWAITING_LINK"] = {}  # admin_id -> True while waiting
    app.bot_data["MEDIA_GROUPS"] = {}  # media_group_id -> list of message payloads

    # handlers
    app.add_handler(CommandHandler("start", start_handler))
    app.add_handler(CommandHandler("lang", lang_handler))
    app.add_handler(CallbackQueryHandler(lang_callback, pattern=r"^lang:"))
    app.add_handler(CommandHandler("link", link_command))
    app.add_handler(CallbackQueryHandler(deactivate_callback, pattern=r"^deact:"))
    app.add_handler(CallbackQueryHandler(unlock_callback, pattern=r"^unlock:"))
    app.add_handler(MessageHandler(filters.ALL & (~filters.COMMAND), link_message))

    app.post_init = post_init

    webhook_path = "webhook"
    webhook_url = WEBHOOK_BASE.rstrip("/") + "/webhook" if WEBHOOK_BASE else None
    logger.info(f"Starting webhook (listening on 0.0.0.0:{PORT}, path=/{webhook_path})")
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=webhook_path,
        webhook_url=webhook_url
    )

if __name__ == "__main__":
    main()
