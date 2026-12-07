import os
import yt_dlp
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler

# --- تنظیمات ---
TOKEN = "9133622541:AAEpz-jg4IYURdeTyoVrGb4Oz2wuB4TVECY"
CHANNEL_USERNAME = "@F1vra" # یوزرنیم کانال اجباری

async def check_membership(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """بررسی عضویت کاربر در کانال"""
    user_id = update.effective_user.id
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        if member.status in ['member', 'administrator', 'creator']:
            return True
        return False
    except Exception:
        return False

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    is_member = await check_membership(update, context)
    if not is_member:
        keyboard = [[InlineKeyboardButton("📢 عضویت در کانال", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("برای استفاده از ربات، ابتدا باید در کانال ما عضو شوید:", reply_markup=reply_markup)
        return
    
    await update.message.reply_text("سلام! لینک ویدیو یوتیوب یا هر سایتی رو برام بفرست تا برات دانلود کنم.")

async def download_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # چک کردن عضویت دوباره (برای امنیت)
    is_member = await check_membership(update, context)
    if not is_member:
        keyboard = [[InlineKeyboardButton("📢 عضویت در کانال", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text("لطفاً ابتدا در کانال عضو شوید:", reply_markup=reply_markup)
        return

    url = update.message.text
    msg = await update.message.reply_text("⏳ در حال دانلود... لطفاً صبر کنید.")
    
    ydl_opts = {
        'format': 'best',
        'outtmpl': 'downloaded_video.mp4',
        'quiet': True
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        
        with open('downloaded_video.mp4', 'rb') as video:
            await update.message.reply_video(video)
        
        os.remove('downloaded_video.mp4')
        await msg.delete()
        
    except Exception as e:
        await msg.edit_text(f"❌ خطا در دانلود: {str(e)}")

async def check_join_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    is_member = await check_membership(update, context)
    if is_member:
        await query.edit_message_text("✅ عضویت شما تایید شد! حالا می‌تونید لینک بفرستید.")
    else:
        await query.edit_message_text("❌ هنوز عضو کانال نشدید! لطفاً اول عضو شید.")

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, download_video))
    # این دکمه برای وقتیه که کاربر عضو میشه و برمی‌گرده
    app.add_handler(CallbackQueryHandler(check_join_callback, pattern="check_join"))
    
    print("Downloader bot is running...")
    app.run_polling()

if __name__ == '__main__':
    main()
