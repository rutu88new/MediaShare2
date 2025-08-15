import os, json, asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

def load_user_lang(users_file, user_id):
    try:
        with open(users_file, "r", encoding="utf-8") as f:
            users = json.load(f)
    except Exception:
        users = {}
    return users.get(str(user_id), "hr")

async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users_file = context.bot_data["USERS_FILE"]
    loc = context.bot_data["LOCALIZATION"]
    admin_ids = context.bot_data["ADMIN_IDS"]
    channel_url = context.bot_data["CHANNEL_URL"]
    channel_username = context.bot_data.get("CHANNEL_USERNAME") or None
    channel_id = context.bot_data.get("CHANNEL_ID") or None
    lm = context.bot_data["LINK_MANAGER"]

    user = update.effective_user
    user_id = user.id
    lang = load_user_lang(users_file, user_id)
    t = loc.t(lang)

    args = context.args or []

    # admin greeting
    if user_id in admin_ids:
        text = t.get("start_admin")
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(t.get("join_channel","Join Channel"), url=channel_url)]])
        await update.message.reply_text(text, parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    # deep link handling
    if args:
        code = args[0]
        post = lm.get_post(code)
        if not post or not post.get("active", True):
            await update.message.reply_text(t.get("link_expired"), parse_mode=ParseMode.HTML)
            return
        # check membership if possible
        can_check = channel_username or channel_id
        is_member = False
        if can_check:
            try:
                chat_identifier = channel_id if channel_id else channel_username
                member = await context.bot.get_chat_member(chat_identifier, user_id)
                if member.status in ("creator","administrator","member"):
                    is_member = True
            except Exception:
                # couldn't verify membership; fall back to ask to join
                is_member = False
        # prepare buttons
        kb_buttons = []
        kb_buttons.append([InlineKeyboardButton(t.get("join_channel"), url=channel_url)])
        kb_buttons.append([InlineKeyboardButton(t.get("unlock_button","Unlock Content"), callback_data=f"unlock:{code}")])
        kb = InlineKeyboardMarkup(kb_buttons)
        # welcome text (flirty)
        await update.message.reply_text(t.get("start_user"), parse_mode=ParseMode.HTML, reply_markup=kb)
        if is_member:
            # auto-deliver content
            await asyncio.sleep(0.5)
            await context.bot.send_message(chat_id=user_id, text=t.get("unlocking","Delivering content..."), parse_mode=ParseMode.HTML)
            from handlers.link import deliver_post_to_user
            await deliver_post_to_user(code, context, user_id, lang)
        return

    # normal /start
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(t.get("join_channel"), url=channel_url)]])
    await update.message.reply_text(t.get("start_user"), parse_mode=ParseMode.HTML, reply_markup=kb)

async def unlock_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data.split(":")[1]
    user_id = query.from_user.id
    users_file = context.bot_data["USERS_FILE"]
    lang = load_user_lang(users_file, user_id)
    await deliver_post_to_user(data, context, user_id, lang)
