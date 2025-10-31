import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, Chat
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from dotenv import load_dotenv
from database import Database
from translations import TRANSLATIONS, LANGUAGES
from config import (
    BACKUP_CHANNEL_1,
    BACKUP_CHANNEL_2,
    PROOF_CHANNEL,
    FORWARD_CHANNEL,
    ADMIN_ID,
    BACKUP_CHANNEL_1_LINK,
    BACKUP_CHANNEL_2_LINK
)

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

db = Database()

# Foydalanuvchi oxirgi javob olgan vaqtini saqlash
user_last_response = {}


async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Foydalanuvchi obuna bo'lganligini tekshirish"""
    try:
        member1 = await context.bot.get_chat_member(BACKUP_CHANNEL_1, user_id)
        member2 = await context.bot.get_chat_member(BACKUP_CHANNEL_2, user_id)

        return (member1.status in ['member', 'administrator', 'creator'] and
                member2.status in ['member', 'administrator', 'creator'])
    except Exception as e:
        logger.error(f"Subscription check error: {e}")
        return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command - tilni tanlash"""
    # YANGI: Faqat shaxsiy chatda ishlash
    if update.effective_chat.type != Chat.PRIVATE:
        return

    user_id = update.effective_user.id
    username = update.effective_user.username or "No_username"

    # Foydalanuvchini bazaga qo'shish
    user = db.get_user(user_id)
    if not user:
        db.add_user(user_id, username)
        user = db.get_user(user_id)

    # Bloklangan foydalanuvchi
    if user.get('blocked'):
        lang = user.get('language', 'en')
        await update.message.reply_text(TRANSLATIONS[lang]['blocked'])
        return

    if not user.get('language'):
        # Tilni tanlash
        keyboard = []
        for lang_code, lang_name in LANGUAGES.items():
            keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"lang_{lang_code}")])

        reply_markup = InlineKeyboardMarkup(keyboard)

        await update.message.reply_text(
            "🌐 Please select your language / Выберите язык / Seleccione idioma\n"
            "اختر اللغة / Choisir la langue / भाषा चुनें / 选择语言",
            reply_markup=reply_markup
        )
    else:
        # Agar til tanlangan bo'lsa
        lang = user.get('language', 'en')

        if not user.get('knowledge_checked'):
            # exchangecp haqida bilimni tekshirish
            await ask_knowledge(update, context, lang)
        elif not user.get('subscription_checked'):
            # Obuna tekshirish
            await check_and_show_channels(update, context, lang, user_id)
        else:
            # Asosiy menyu
            await show_main_menu(update, context, lang)


async def ask_knowledge(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    """exchangecp haqida bilishni so'rash"""
    text = TRANSLATIONS[lang]['ask_knowledge']

    keyboard = [
        [
            InlineKeyboardButton(TRANSLATIONS[lang]['yes'], callback_data="know_yes"),
            InlineKeyboardButton(TRANSLATIONS[lang]['no'], callback_data="know_no")
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.message:
        await update.message.reply_text(text, reply_markup=reply_markup)
    else:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup)


async def check_and_show_channels(update, context: ContextTypes.DEFAULT_TYPE, lang: str, user_id: int):
    """Guruhlarga obuna bo'lishni ko'rsatish"""
    is_subscribed = await check_subscription(user_id, context)

    if is_subscribed:
        # Obuna tasdiqlangan
        db.update_user(user_id, {'subscription_checked': True})
        await show_bot_info(update, context, lang)
    else:
        # Obuna talab qilish
        text = TRANSLATIONS[lang]['subscribe_request']

        # TO'G'RI linklar bilan tugmalar
        keyboard = [
            [InlineKeyboardButton(TRANSLATIONS[lang]['channel_1'], url=BACKUP_CHANNEL_1_LINK)],
            [InlineKeyboardButton(TRANSLATIONS[lang]['channel_2'], url=BACKUP_CHANNEL_2_LINK)],
            [InlineKeyboardButton(TRANSLATIONS[lang]['check_subscription'], callback_data="check_sub")],
            [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_start")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        if update.message:
            await update.message.reply_text(text, reply_markup=reply_markup)
        elif update.callback_query:
            await update.callback_query.message.edit_text(text, reply_markup=reply_markup)


async def show_bot_info(update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    """Bot haqida to'liq ma'lumot"""
    text = TRANSLATIONS[lang]['bot_info']

    keyboard = [
        [InlineKeyboardButton(TRANSLATIONS[lang]['start_exchange'], callback_data="start_exchange")],
        [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_channels")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(text, reply_markup=reply_markup)


async def show_main_menu(update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    """Asosiy menyu"""
    text = TRANSLATIONS[lang]['main_menu']

    keyboard = [
        [InlineKeyboardButton(TRANSLATIONS[lang]['help'], callback_data="help")],
        [InlineKeyboardButton(TRANSLATIONS[lang]['change_language'], callback_data="change_lang")]
    ]

    # Admin uchun qo'shimcha tugma
    user_id = update.effective_user.id if update.effective_user else None
    if user_id and user_id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("👑 Admin Panel", callback_data="admin_panel")])

    reply_markup = InlineKeyboardMarkup(keyboard)

    if update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.message.edit_text(text, reply_markup=reply_markup)
    else:
        await update.message.reply_text(text, reply_markup=reply_markup)


async def show_admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str):
    """Admin panel"""
    stats = db.get_statistics()

    text = f"""👑 ADMIN PANEL

📊 Statistics:
━━━━━━━━━━━━━━━
👥 Total users: {stats['total_users']}
✅ Active users: {stats['active_users']}
🚫 Blocked users: {stats['blocked_users']}
📤 Total uploads: {stats['total_uploads']}
━━━━━━━━━━━━━━━

Select an option:"""

    keyboard = [
        [InlineKeyboardButton("📊 Detailed Stats", callback_data="admin_stats")],
        [InlineKeyboardButton("📢 Broadcast Message", callback_data="admin_broadcast")],
        [InlineKeyboardButton("👥 Users List", callback_data="admin_users")],
        [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.callback_query.message.edit_text(text, reply_markup=reply_markup)


async def show_my_stats(update: Update, context: ContextTypes.DEFAULT_TYPE, lang: str, user_id: int):
    """Foydalanuvchi statistikasi"""
    user = db.get_user(user_id)
    username = user.get('username', 'Unknown')
    uploads = user.get('uploads_count', 0)

    text = TRANSLATIONS[lang]['stats_text'].format(
        username=username,
        uploads=uploads
    )

    keyboard = [
        [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.callback_query.message.edit_text(text, reply_markup=reply_markup)


async def handle_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Video, rasm va har qanday fayllarni qabul qilish"""
    # YANGI: Faqat shaxsiy chatda ishlash
    if update.effective_chat.type != Chat.PRIVATE:
        logger.info(f"Media received from group {update.effective_chat.id}, ignoring...")
        return

    user_id = update.effective_user.id
    username = update.effective_user.username or f"User_{user_id}"
    user = db.get_user(user_id)

    # Foydalanuvchi tekshiruvi
    if not user:
        await update.message.reply_text("⚠️ Please use /start first")
        return

    if user.get('blocked'):
        lang = user.get('language', 'en')
        await update.message.reply_text(TRANSLATIONS[lang]['blocked'])
        return

    if not user.get('subscription_checked'):
        lang = user.get('language', 'en')
        await update.message.reply_text(TRANSLATIONS[lang]['not_subscribed'])
        return

    lang = user.get('language', 'en')

    try:
        # Kanal ID'sini tekshirish
        if not FORWARD_CHANNEL:
            logger.error("FORWARD_CHANNEL not configured!")
            await update.message.reply_text("⚠️ Forward channel not configured. Please contact admin.")
            return

        # Foydalanuvchi nomini qo'shib caption yaratish
        caption = f"👤 From: @{username}\n"
        if update.message.caption:
            caption += f"\n📝 Caption: {update.message.caption}"

        # Turli media turlarini forward qilish
        if update.message.photo:
            photo = update.message.photo[-1]
            await context.bot.send_photo(
                chat_id=FORWARD_CHANNEL,
                photo=photo.file_id,
                caption=caption[:1024]
            )
            media_type = "Photo"

        elif update.message.video:
            video = update.message.video
            await context.bot.send_video(
                chat_id=FORWARD_CHANNEL,
                video=video.file_id,
                caption=caption[:1024]
            )
            media_type = "Video"

        elif update.message.document:
            document = update.message.document
            await context.bot.send_document(
                chat_id=FORWARD_CHANNEL,
                document=document.file_id,
                caption=caption[:1024]
            )
            media_type = "Document"

        elif update.message.audio:
            audio = update.message.audio
            await context.bot.send_audio(
                chat_id=FORWARD_CHANNEL,
                audio=audio.file_id,
                caption=caption[:1024]
            )
            media_type = "Audio"

        elif update.message.voice:
            voice = update.message.voice
            await context.bot.send_voice(
                chat_id=FORWARD_CHANNEL,
                voice=voice.file_id,
                caption=caption[:1024]
            )
            media_type = "Voice"

        elif update.message.video_note:
            video_note = update.message.video_note
            await context.bot.send_video_note(
                chat_id=FORWARD_CHANNEL,
                video_note=video_note.file_id
            )
            await context.bot.send_message(
                chat_id=FORWARD_CHANNEL,
                text=caption
            )
            media_type = "Video Note"

        elif update.message.animation:
            animation = update.message.animation
            await context.bot.send_animation(
                chat_id=FORWARD_CHANNEL,
                animation=animation.file_id,
                caption=caption[:1024]
            )
            media_type = "GIF"

        else:
            await update.message.reply_text(
                TRANSLATIONS[lang]['unsupported_media']
            )
            return

        # Statistikani yangilash
        db.increment_user_uploads(user_id)

        # YANGI: Faqat birinchi yuborishda javob qaytarish
        import time
        current_time = time.time()
        last_response_time = user_last_response.get(user_id, 0)

        # Agar 5 soniyadan ko'proq vaqt o'tgan bo'lsa, javob qaytarish
        if current_time - last_response_time > 5:
            keyboard = [
                [InlineKeyboardButton(TRANSLATIONS[lang]['send_more'], callback_data="send_more")],
                [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                TRANSLATIONS[lang]['content_received'],
                reply_markup=reply_markup
            )

            # Oxirgi javob vaqtini yangilash
            user_last_response[user_id] = current_time

        logger.info(f"Media forwarded: {media_type} from @{username} (ID: {user_id})")

    except Exception as e:
        logger.error(f"Media forward error: {e}")
        await update.message.reply_text(
            f"{TRANSLATIONS[lang]['error']}\n\nError details: {str(e)}"
        )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Text xabarlarini qabul qilish (link va boshqalar)"""
    # YANGI: Faqat shaxsiy chatda ishlash
    if update.effective_chat.type != Chat.PRIVATE:
        logger.info(f"Text received from group {update.effective_chat.id}, ignoring...")
        return

    user_id = update.effective_user.id
    username = update.effective_user.username or f"User_{user_id}"
    user = db.get_user(user_id)

    if not user or not user.get('subscription_checked'):
        lang = user.get('language', 'en') if user else 'en'
        await update.message.reply_text(TRANSLATIONS[lang]['not_subscribed'])
        return

    lang = user.get('language', 'en')
    text = update.message.text

    try:
        # Text xabarni forward qilish
        message_text = f"👤 From: @{username}\n\n📝 Message:\n{text}"

        await context.bot.send_message(
            chat_id=FORWARD_CHANNEL,
            text=message_text[:4096]
        )

        # Statistikani yangilash
        db.increment_user_uploads(user_id)

        # YANGI: Faqat birinchi yuborishda javob qaytarish
        import time
        current_time = time.time()
        last_response_time = user_last_response.get(user_id, 0)

        # Agar 5 soniyadan ko'proq vaqt o'tgan bo'lsa, javob qaytarish
        if current_time - last_response_time > 5:
            keyboard = [
                [InlineKeyboardButton(TRANSLATIONS[lang]['send_more'], callback_data="send_more")],
                [InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)

            await update.message.reply_text(
                TRANSLATIONS[lang]['content_received'],
                reply_markup=reply_markup
            )

            # Oxirgi javob vaqtini yangilash
            user_last_response[user_id] = current_time

        logger.info(f"Text forwarded from @{username} (ID: {user_id})")

    except Exception as e:
        logger.error(f"Text forward error: {e}")
        await update.message.reply_text(TRANSLATIONS[lang]['error'])


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Callback query handler"""
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    data = query.data
    user = db.get_user(user_id)
    lang = user.get('language', 'en') if user else 'en'

    # Til tanlash
    if data.startswith("lang_"):
        selected_lang = data.split("_")[1]
        db.update_user(user_id, {'language': selected_lang})
        await ask_knowledge(update, context, selected_lang)

    # Bilim tekshiruvi
    elif data == "know_yes":
        db.update_user(user_id, {'knowledge_checked': True})
        await check_and_show_channels(update, context, lang, user_id)

    elif data == "know_no":
        db.update_user(user_id, {'blocked': True})
        await query.message.edit_text(TRANSLATIONS[lang]['blocked'])

    # Obuna tekshiruvi
    elif data == "check_sub":
        is_subscribed = await check_subscription(user_id, context)
        if is_subscribed:
            db.update_user(user_id, {'subscription_checked': True})
            await show_bot_info(update, context, lang)
        else:
            await query.answer(TRANSLATIONS[lang]['not_subscribed_alert'], show_alert=True)

    # Exchange boshlash
    elif data == "start_exchange":
        await show_main_menu(update, context, lang)

    # Statistika
    elif data == "my_stats":
        await show_my_stats(update, context, lang, user_id)

    # Yordam
    elif data == "help":
        text = TRANSLATIONS[lang]['help_text']
        keyboard = [[InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(text, reply_markup=reply_markup)

    # Tilni o'zgartirish
    elif data == "change_lang":
        keyboard = []
        for lang_code, lang_name in LANGUAGES.items():
            keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"newlang_{lang_code}")])
        keyboard.append([InlineKeyboardButton(TRANSLATIONS[lang]['back'], callback_data="back_to_main")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(TRANSLATIONS[lang]['select_language'], reply_markup=reply_markup)

    elif data.startswith("newlang_"):
        new_lang = data.split("_")[1]
        db.update_user(user_id, {'language': new_lang})
        await show_main_menu(update, context, new_lang)

    # Admin panel
    elif data == "admin_panel":
        if user_id == ADMIN_ID:
            await show_admin_panel(update, context, lang)
        else:
            await query.answer("❌ Access denied!", show_alert=True)

    # Ko'proq yuborish
    elif data == "send_more":
        await show_main_menu(update, context, lang)

    # Orqaga qaytish tugmalari
    elif data == "back_to_start":
        db.update_user(user_id, {
            'language': None,
            'knowledge_checked': False,
            'subscription_checked': False
        })
        keyboard = []
        for lang_code, lang_name in LANGUAGES.items():
            keyboard.append([InlineKeyboardButton(lang_name, callback_data=f"lang_{lang_code}")])
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.message.edit_text(
            "🌐 Please select your language / Выберите язык",
            reply_markup=reply_markup
        )

    elif data == "back_to_channels":
        await check_and_show_channels(update, context, lang, user_id)

    elif data == "back_to_main":
        await show_main_menu(update, context, lang)


def main():
    """Botni ishga tushirish"""
    token = os.getenv('BOT_TOKEN')

    if not token:
        logger.error("BOT_TOKEN topilmadi! .env faylini tekshiring.")
        return

    application = Application.builder().token(token).build()

    # Handlerlar
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(callback_handler))

    # Media handlerlar - FAQAT shaxsiy chatda
    application.add_handler(MessageHandler(
        (filters.PHOTO | filters.VIDEO | filters.Document.ALL |
         filters.AUDIO | filters.VOICE | filters.VIDEO_NOTE |
         filters.ANIMATION) & filters.ChatType.PRIVATE,
        handle_media
    ))

    # Text handler - FAQAT shaxsiy chatda
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        handle_text
    ))

    # Botni ishga tushirish
    logger.info("✅ Bot ishga tushdi!")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()