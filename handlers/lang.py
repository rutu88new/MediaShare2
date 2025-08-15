import json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

LANG_MAP = {
    "rs":"rs",
    "hr":"hr",
    "en":"en",
    "es":"es"
}

async def lang_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users_file = context.bot_data["USERS_FILE"]
    loc = context.bot_data["LOCALIZATION"]
    t = loc.t("hr")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇷🇸 Serbian", callback_data="lang:rs")],
        [InlineKeyboardButton("🇭🇷 Croatian", callback_data="lang:hr")],
        [InlineKeyboardButton("🇬🇧 English", callback_data="lang:en")],
        [InlineKeyboardButton("🇪🇸 Spanish", callback_data="lang:es")]
    ])
    await update.message.reply_text(t.get("choose_lang"), reply_markup=kb)

async def lang_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    code = query.data.split(":")[1]
    user_id = query.from_user.id
    users_file = context.bot_data["USERS_FILE"]
    try:
        with open(users_file, "r", encoding="utf-8") as f:
            users = json.load(f)
    except Exception:
        users = {}
    users[str(user_id)] = code
    with open(users_file, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)
    loc = context.bot_data["LOCALIZATION"]
    t = loc.t(code)
    # confirm in chosen language
    await query.edit_message_text(t.get("choose_lang") + "\n\n" + ("✅ " + t.get("lang_selected","Language selected.")))
