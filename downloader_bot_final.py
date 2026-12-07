import os
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

TOKEN = "9133622541:AAEpz-jg4IYURdeTyoVrGb4Oz2wuB4TVECY"
CHANNEL_USERNAME = "@F1vra"

async def check_membership(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=update.effective_user.id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception:
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_membership(update, context):
        keyboard = [[InlineKeyboardButton("📢 عضویت در کانال", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]]
        await update.message.reply_text("برای استفاده از ربات، ابتدا باید در کانال ما عضو شوید:", reply_markup=InlineKeyboardMarkup(keyboard))
        return
    await update.message.reply_text("سلام! لینک ویدیو (یوتیوب، اینستاگرام، تیک‌تاک) رو برام بفرست تا برات دانلود کنم.")

async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await check_membership(update, context):
        keyboard = [[InlineKeyboardButton("📢 عضویت در کانال", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]]
        await update.message.reply_text("لطفاً ابتدا در کانال عضو شوید:", reply_markup=InlineKeyboardMarkup(keyboard))
        return

    url = update.message.text
    msg = await update.message.reply_text("⏳ در حال دانلود... لطفاً صبر کنید.")

    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': 'video.mp4',
        'quiet': True,
        'no_warnings': True,
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'nocheckcertificate': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'ویدیو')

        with open('video.mp4', 'rb') as video:
            await update.message.reply_video(video, caption=title)
        
        os.remove('video.mp4')
        await msg.delete()

    except Exception as e:
        error_str = str(e)
        if "Sign in" in error_str:
            await msg.edit_text("❌ یوتیوب فعلاً اجازه دانلود بدون لاگین رو نمی‌ده. لطفاً بعداً تلاش کنید.")
        else:
            await msg.edit_text(f"❌ خطا: {error_str[:150]}")

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_video))
    print("Downloader Bot is running...")
    app.run_polling()

if __name__ == '__main__':
    main()
