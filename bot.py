import json, os, time, html, requests

CFG = json.load(open("config.json", encoding="utf-8"))
TOKEN = CFG["token"]
ADMIN = int(CFG["admin_id"])
API = f"https://api.telegram.org/bot{TOKEN}"

# --- تنظیمات فایل‌ها ---
BOOK_AI = "book.pdf"
BOOK_PRIDE = "pride-bedoun-sardard.pdf"
SAMPLE = "sample.pdf"
PAID_FILE = "paid.json"

paid = set(json.load(open(PAID_FILE))) if os.path.exists(PAID_FILE) else set()
waiting = {}

def save_paid():
    json.dump(sorted(paid), open(PAID_FILE, "w"))

def call(method, **p):
    try:
        return requests.post(f"{API}/{method}", json=p, timeout=60).json()
    except Exception as e:
        print("call error:", e)
        return {}

def send(chat, text, buttons=None):
    p = {"chat_id": chat, "text": text, "parse_mode": "HTML"}
    if buttons:
        p["reply_markup"] = {"inline_keyboard": buttons}
    return call("sendMessage", **p)

def send_doc(chat, path, caption=""):
    try:
        with open(path, "rb") as f:
            requests.post(f"{API}/sendDocument", data={"chat_id": chat, "caption": caption},
                          files={"document": f}, timeout=180)
    except Exception as e:
        print("doc error:", e)

def welcome(chat, uid):
    rows = [
        [{"text": "📖 کتاب هوش مصنوعی", "callback_data": "book_ai"}],
        [{"text": "🚗 کتاب پراید", "callback_data": "book_pride"}]
    ]
    send(chat, "سلام! 👋\nبه فروشگاه کتاب خوش آمدید.\n"
               "لطفاً کتاب مورد نظر خود را انتخاب کنید:\n\n"
               "✅ خرید شما کاملاً امن است. در صورت هرگونه مشکل می‌توانید با پشتیبانی در ارتباط باشید.", rows)

def show_book_menu(chat, uid, book_type):
    if book_type == "ai":
        title = "کتاب «پول‌ساز با هوش مصنوعی»"
        price_toman = CFG.get('price_toman_ai', 40000)
        price_ton = CFG.get('price_ton_ai', 0.5)
    else:
        title = "کتاب «پراید بدون سردرد»"
        price_toman = CFG.get('price_toman_pride', 50000)
        price_ton = CFG.get('price_ton_pride', 0.5)

    rows = [
        [{"text": "📖 نمونه‌ی رایگان", "callback_data": f"sample_{book_type}"}],
        [{"text": f"🛒 خرید ({price_toman:,} تومان)", "callback_data": f"buy_{book_type}"}]
    ]
    
    if f"{uid}_{book_type}" in paid:
        rows[1] = [{"text": "📥 دریافت دوباره کتاب", "callback_data": f"again_{book_type}"}]

    send(chat, f"{title}\n\nقیمت: <b>{price_toman:,} تومان</b> یا <b>{price_ton} TON</b>\n"
               "اول نمونه رو ببین، بعد اگه خوشت اومد کاملش رو بگیر.", rows)

def show_methods(chat, book_type):
    price = CFG['price_toman_ai'] if book_type == "ai" else CFG.get('price_toman_pride', 50000)
    ton_price = CFG['price_ton_ai'] if book_type == "ai" else CFG.get('price_ton_pride', 0.5)
    send(chat, f"قیمت نسخه‌ی کامل: <b>{price:,} تومان</b> یا <b>{ton_price} TON</b>\n\nروش پرداخت رو انتخاب کن:",
         [[{"text": "💳 کارت‌به‌کارت", "callback_data": f"card_{book_type}"}],
          [{"text": "💎 پرداخت با TON", "callback_data": f"ton_{book_type}"}]])

def pay_card(chat, uid, book_type):
    waiting[uid] = f"card_{book_type}"
    price = CFG['price_toman_ai'] if book_type == "ai" else CFG.get('price_toman_pride', 50000)
    send(chat, f"💳 مبلغ <b>{price:,} تومان</b> رو به این کارت واریز کن:\n\n"
               f"<code>{CFG['card_number']}</code>\nبه نام: {html.escape(CFG['card_owner'])}\n\n"
               "بعد از واریز، <b>عکس رسید</b> رو همین‌جا بفرست. بعد از بررسی، کتاب برات ارسال می‌شه.\n\n"
               "🔒 <b>اطمینان کامل:</b> پول شما گم نمی‌شه. اگر هر سوالی داشتی، می‌تونی تماس بگیری یا پیام بدی:\n"
               f"📞 {CFG.get('support_phone', '')}\n"
               f"💬 {CFG.get('support_id', '')}")

def pay_ton(chat, uid, book_type):
    waiting[uid] = f"ton_{book_type}"
    ton_price = CFG['price_ton_ai'] if book_type == "ai" else CFG.get('price_ton_pride', 0.5)
    send(chat, f"💎 مقدار <b>{ton_price} TON</b> رو به این آدرس بفرست:\n\n"
               f"<code>{CFG['ton_wallet']}</code>\n\nتو بخش کامنت (Memo) این کد رو بنویس:\n"
               f"<code>book-{book_type}-{uid}</code>\n\n"
               "بعد از ارسال، <b>اسکرین‌شات تراکنش</b> یا هش تراکنش رو همین‌جا بفرست.\n\n"
               "🔒 <b>اطمینان کامل:</b> پول شما گم نمی‌شه. اگر هر سوالی داشتی، می‌تونی تماس بگیری یا پیام بدی:\n"
               f"📞 {CFG.get('support_phone', '')}\n"
               f"💬 {CFG.get('support_id', '')}")

def on_message(m):
    chat = m["chat"]["id"]
    u = m["from"]
    uid = u["id"]
    text = m.get("text", "")
    if text.startswith("/start"):
        return welcome(chat, uid)
    if text.startswith("/id"):
        return send(chat, f"آیدی عددی تو: <code>{uid}</code>")
    
    if uid in waiting and (m.get("photo") or m.get("document") or text):
        method_status = waiting.pop(uid)
        book_type = method_status.split("_")[1] if "_" in method_status else "ai"
        method = method_status.split("_")[0]

        call("forwardMessage", chat_id=ADMIN, from_chat_id=chat, message_id=m["message_id"])
        name = html.escape(u.get("first_name", ""))
        un = "@" + u["username"] if u.get("username") else "بدون یوزرنیم"
        book_name = "هوش مصنوعی" if book_type == "ai" else "پراید"
        
        send(ADMIN, f"🧾 سفارش جدید\nکتاب: {book_name}\nکاربر: {name} ({html.escape(un)})\nآیدی: <code>{uid}</code>\n"
                    f"روش: {'کارت‌به‌کارت' if method == 'card' else 'TON'}",
             [[{"text": "✅ تأیید و ارسال", "callback_data": f"ok:{book_type}:{uid}"},
               {"text": "❌ رد", "callback_data": f"no:{uid}"}]])
        return send(chat, "رسیدت دریافت شد ✅ بعد از بررسی، کتاب برات ارسال می‌شه.\n\n"
                          "🔒 اگر نگرانی داری، می‌تونی با پشتیبانی تماس بگیری:\n"
                          f"📞 {CFG.get('support_phone', '')}\n"
                          f"💬 {CFG.get('support_id', '')}")

    send(chat, "برای شروع /start رو بزن 🙂")

def on_callback(q):
    data = q["data"]
    uid = q["from"]["id"]
    chat = q["message"]["chat"]["id"]
    call("answerCallbackQuery", callback_query_id=q["id"])
    
    if data == "book_ai":
        show_book_menu(chat, uid, "ai")
    elif data == "book_pride":
        show_book_menu(chat, uid, "pride")
    elif data.startswith("sample_"):
        send_doc(chat, SAMPLE, "نمونه‌ی رایگان 📖")
    elif data.startswith("buy_"):
        book_type = data.split("_")[1]
        show_methods(chat, book_type)
    elif data.startswith("card_"):
        book_type = data.split("_")[1]
        pay_card(chat, uid, book_type)
    elif data.startswith("ton_"):
        book_type = data.split("_")[1]
        pay_ton(chat, uid, book_type)
    elif data.startswith("again_"):
        book_type = data.split("_")[1]
        file_path = BOOK_AI if book_type == "ai" else BOOK_PRIDE
        if f"{uid}_{book_type}" in paid:
            send_doc(chat, file_path, "کتاب کامل 📥")
    elif data.startswith(("ok:", "no:")):
        if uid != ADMIN:
            return
        parts = data.split(":")
        action = parts[0]
        
        if action == "ok":
            book_type = parts[1]
            target = int(parts[2])
            file_path = BOOK_AI if book_type == "ai" else BOOK_PRIDE
            book_name = "هوش مصنوعی" if book_type == "ai" else "پراید"
            
            if f"{target}_{book_type}" in paid:
                return send(chat, "ℹ️ کتاب قبلاً برای این کاربر ارسال شده.")
            
            paid.add(f"{target}_{book_type}")
            save_paid()
            send_doc(target, file_path, f"ممنون از خریدت! 🎉 کتاب {book_name} اینجاست.")
            send(chat, f"✅ کتاب {book_name} برای {target} ارسال شد.")
        else:
            target = int(parts[1])
            send(target, "رسیدت تأیید نشد. اگه اشتباهی شده، با /start دوباره شروع کن.")
            send(chat, f"❌ سفارش {target} رد شد.")

def handle(u):
    if "message" in u:
        on_message(u["message"])
    elif "callback_query" in u:
        on_callback(u["callback_query"])

if ADMIN == 0:
    print("⚠️ admin_id هنوز تنظیم نشده. /id رو به ربات بفرست و تو config.json بذار.")
print("Bot is running...")
offset = None
while True:
    try:
        r = requests.get(f"{API}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=40).json()
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            try:
                handle(u)
            except Exception as e:
                print("handler error:", e)
    except Exception as e:
        print("network error:", e)
        time.sleep(3)
