import os, json, threading, time, logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, InputMediaVideo, InputMediaDocument
from telegram.constants import ParseMode
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)

# temporary in-memory awaiting state and media_group aggregator
AWAITING = {}  # admin_id -> True
MEDIA_GROUPS = {}  # media_group_id -> {"items":[], "caption":"", "admin":id, "timer":timer}

def admin_lang(context, user_id):
    users_file = context.bot_data["USERS_FILE"]
    try:
        with open(users_file, "r", encoding="utf-8") as f:
            users = json.load(f)
    except Exception:
        users = {}
    return users.get(str(user_id), "hr")

def finalize_media_group(bot_data, media_group_id):
    mg = MEDIA_GROUPS.pop(media_group_id, None)
    if not mg:
        return
    items = mg["items"]
    caption = mg.get("caption","")
    admin_id = mg.get("admin")
    lm = bot_data["LINK_MANAGER"]
    post = {"media": items, "caption": caption}
    code = lm.create_post(post)
    # notify admin
    import asyncio
    async def notify():
        try:
            bot = bot_data.get("_bot")
            t = bot_data["LOCALIZATION"].t(admin_lang(bot_data, admin_id))
            bot_username = (await bot.get_me()).username
            link = f"https://t.me/{bot_username}?start={code}"
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(t.get("deactivate_button","Deactivate"), callback_data=f"deact:{code}")]])
            await bot.send_message(chat_id=admin_id, text=f"{t.get('link_created')}\n```{link}```", parse_mode=ParseMode.HTML, reply_markup=kb)
        except Exception:
            logger.exception("Failed to notify admin with link")
    asyncio.create_task(notify())

async def link_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    admin_ids = context.bot_data["ADMIN_IDS"]
    loc = context.bot_data["LOCALIZATION"]
    t = loc.t(admin_lang(context, user_id))
    if user_id not in admin_ids:
        await update.message.reply_text("❌ Unauthorized.")
        return
    AWAITING[user_id] = True
    await update.message.reply_text(t.get("link_prompt"))

async def link_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    if user_id not in AWAITING:
        return
    msg = update.message
    lm = context.bot_data["LINK_MANAGER"]
    loc = context.bot_data["LOCALIZATION"]
    t = loc.t(admin_lang(context, user_id))

    mgid = getattr(msg, "media_group_id", None)
    # mark bot in bot_data for notify tasks
    context.bot_data["_bot"] = context.bot

    if mgid:
        # handle media group aggregation
        entry = MEDIA_GROUPS.get(mgid)
        item = None
        if msg.photo:
            file_id = msg.photo[-1].file_id
            item = {"type":"photo","file_id":file_id}
        elif msg.video:
            item = {"type":"video","file_id": msg.video.file_id}
        elif msg.document:
            item = {"type":"document","file_id": msg.document.file_id}
        caption = msg.caption if msg.caption else ""
        if entry:
            entry["items"].append(item)
            if caption:
                entry["caption"] = caption
        else:
            MEDIA_GROUPS[mgid] = {"items":[item] if item else [], "caption": caption, "admin": user_id}
            timer = threading.Timer(1.5, finalize_media_group, args=(context.bot_data, mgid))
            MEDIA_GROUPS[mgid]["timer"] = timer
            timer.start()
        return

    # single message (text or single media)
    media = []
    caption = ""
    if msg.photo:
        media.append({"type":"photo","file_id": msg.photo[-1].file_id})
        caption = msg.caption if msg.caption else ""
    elif msg.video:
        media.append({"type":"video","file_id": msg.video.file_id})
        caption = msg.caption if msg.caption else ""
    elif msg.document:
        media.append({"type":"document","file_id": msg.document.file_id})
        caption = msg.caption if msg.caption else ""
    elif msg.text:
        caption = msg.text

    post = {"media": media, "caption": caption}
    code = lm.create_post(post)
    AWAITING.pop(user_id, None)
    bot_username = (await context.bot.get_me()).username
    link = f"https://t.me/{bot_username}?start={code}"
    kb = InlineKeyboardMarkup([[InlineKeyboardButton(t.get("deactivate_button","Deactivate"), callback_data=f"deact:{code}")]])
    await update.message.reply_text(f"{t.get('link_created')}\n```{link}```", parse_mode=ParseMode.HTML, reply_markup=kb)

async def deactivate_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    code = query.data.split(":")[1]
    lm = context.bot_data["LINK_MANAGER"]
    lm.deactivate_post(code)
    user_id = query.from_user.id
    t = context.bot_data["LOCALIZATION"].t(admin_lang(context, user_id))
    await query.edit_message_text(t.get("link_deactivated","Link deactivated."), parse_mode=ParseMode.HTML)

async def deliver_post_to_user(code, context, user_id, lang):
    lm = context.bot_data["LINK_MANAGER"]
    post = lm.get_post(code)
    loc = context.bot_data["LOCALIZATION"]
    t = loc.t(lang)
    if not post or not post.get("active", True):
        await context.bot.send_message(chat_id=user_id, text=t.get("link_expired"), parse_mode=ParseMode.HTML)
        return
    if post.get("media"):
        for item in post["media"]:
            if item["type"] == "photo":
                await context.bot.send_photo(chat_id=user_id, photo=item["file_id"], caption=post.get("caption",""), parse_mode=ParseMode.HTML)
            elif item["type"] == "video":
                await context.bot.send_video(chat_id=user_id, video=item["file_id"], caption=post.get("caption",""), parse_mode=ParseMode.HTML)
            else:
                await context.bot.send_document(chat_id=user_id, document=item["file_id"], caption=post.get("caption",""), parse_mode=ParseMode.HTML)
    else:
        await context.bot.send_message(chat_id=user_id, text=post.get("caption",""), parse_mode=ParseMode.HTML)
