import json, os, time, html, requests

CFG = json.load(open("config.json", encoding="utf-8"))
BOOKS = json.load(open("books.json", encoding="utf-8"))

TOKEN = CFG["token"]
ADMIN = int(CFG["admin_id"])
API = f"https://api.telegram.org/bot{TOKEN}"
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
    text = (
        "سلام! 👋 به فروشگاه کتاب ما خوش آمدید.\n\n"
        "🌟 <b>«اعتماد ساختنی است؛ ما قدم به قدم کنار شما هستیم.»</b>\n\n"
        "اینجا کتاب‌هایی برای یادگیری آسان و بدون استرس داریم؛ "
        "مخصوص افرادی که با ADHD (تمرکز پایین) دست و پنجه نرم می‌کنند یا افراد مسن.\n"
        "همه کتاب‌ها <b>نمونه رایگان</b> دارن تا با خیال راحت انتخاب کنید.\n\n"
        "✅ <b>خرید کاملاً امن است.</b> در صورت هرگونه سوال یا مشکل، ما همیشه در دسترس هستیم:\n"
        f"📞 {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}\n\n"
        "لطفاً کتاب مورد نظر خود را انتخاب کنید:"
    )
    
    rows = []
    for key, book in BOOKS.items():
        rows.append([{"text": f"📚 {book['title']}", "callback_data": f"book_{key}"}])
    
    send(chat, text, rows)

def show_book_menu(chat, uid, book_key):
    book = BOOKS[book_key]
    rows = [
        [{"text": "📖 نمونه‌ی رایگان (ببینید و مقایسه کنید)", "callback_data": f"sample_{book_key}"}],
        [{"text": f"🛒 خرید نسخه کامل ({book['price_toman']:,} تومان)", "callback_data": f"buy_{book_key}"}]
    ]
    
    if f"{uid}_{book_key}" in paid:
        rows[1] = [{"text": "📥 دریافت دوباره کتاب (خریداری شده)", "callback_data": f"again_{book_key}"}]

    text = (
        f"<b>{book['title']}</b>\n\n"
        f"قیمت: <b>{book['price_toman']:,} تومان</b> یا <b>{book['price_ton']} TON</b>\n\n"
        "🔹 این کتاب مخصوص یادگیری راحت و گام‌به‌گام طراحی شده است.\n"
        "🔹 اول نمونه رایگان را دانلود کنید و در صورت رضایت، نسخه کامل را تهیه نمایید.\n\n"
        f"📞 پشتیبانی: {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text, rows)

def show_methods(chat, book_key):
    book = BOOKS[book_key]
    text = (
        f"قیمت نسخه‌ی کامل: <b>{book['price_toman']:,} تومان</b> یا <b>{book['price_ton']} TON</b>\n\n"
        "روش پرداخت رو انتخاب کن:\n"
        "🔒 <b>اطمینان کامل:</b> در صورت هرگونه نارضایتی، با پشتیبانی تماس بگیرید."
    )
    send(chat, text,
         [[{"text": "💳 کارت‌به‌کارت (امن)", "callback_data": f"card_{book_key}"}],
          [{"text": "💎 پرداخت با TON", "callback_data": f"ton_{book_key}"}]])

def pay_card(chat, uid, book_key):
    waiting[uid] = f"card_{book_key}"
    book = BOOKS[book_key]
    text = (
        f"💳 مبلغ <b>{book['price_toman']:,} تومان</b> رو به این کارت واریز کن:\n\n"
        f"<code>{CFG['card_number']}</code>\nبه نام: {html.escape(CFG['card_owner'])}\n\n"
        "بعد از واریز، <b>عکس رسید</b> رو همین‌جا بفرست. بعد از بررسی، کتاب برات ارسال می‌شه.\n\n"
        "🔒 <b>خرید شما کاملاً امن است.</b> اگر هر سوالی داشتی، تماس بگیر:\n"
        f"📞 {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text)

def pay_ton(chat, uid, book_key):
    waiting[uid] = f"ton_{book_key}"
    book = BOOKS[book_key]
    text = (
        f"💎 مقدار <b>{book['price_ton']} TON</b> رو به این آدرس بفرست:\n\n"
        f"<code>{CFG['ton_wallet']}</code>\n\nتو بخش کامنت (Memo) این کد رو بنویس:\n"
        f"<code>book-{book_key}-{uid}</code>\n\n"
        "بعد از ارسال، <b>اسکرین‌شات تراکنش</b> رو بفرست.\n\n"
        "🔒 <b>اطمینان کامل:</b> پول شما گم نمی‌شه.\n"
        f"📞 {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text)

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
        book_key = method_status.split("_")[1] if "_" in method_status else "ai"
        method = method_status.split("_")[0]

        call("forwardMessage", chat_id=ADMIN, from_chat_id=chat, message_id=m["message_id"])
        name = html.escape(u.get("first_name", ""))
        un = "@" + u["username"] if u.get("username") else "بدون یوزرنیم"
        book_title = BOOKS[book_key]['title']
        
        send(ADMIN, f"🧾 سفارش جدید\n{book_title}\nکاربر: {name} ({html.escape(un)})\nآیدی: <code>{uid}</code>\n"
                    f"روش: {'کارت‌به‌کارت' if method == 'card' else 'TON'}",
             [[{"text": "✅ تأیید و ارسال", "callback_data": f"ok:{book_key}:{uid}"},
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
    
    if data.startswith("book_"):
        show_book_menu(chat, uid, data.split("_")[1])
    elif data.startswith("sample_"):
        book_key = data.split("_")[1]
        send_doc(chat, BOOKS[book_key]['sample'], f"نمونه‌ی رایگان {BOOKS[book_key]['title']} 📖\n\n"
                                                  "اگر پسندیدی، نسخه کامل را خریداری کن.")
    elif data.startswith("buy_"):
        show_methods(chat, data.split("_")[1])
    elif data.startswith("card_"):
        pay_card(chat, uid, data.split("_")[1])
    elif data.startswith("ton_"):
        pay_ton(chat, uid, data.split("_")[1])
    elif data.startswith("again_"):
        book_key = data.split("_")[1]
        if f"{uid}_{book_key}" in paid:
            send_doc(chat, BOOKS[book_key]['full'], "کتاب کامل 📥")
    elif data.startswith(("ok:", "no:")):
        if uid != ADMIN:
            return
        parts = data.split(":")
        action = parts[0]
        
        if action == "ok":
            book_key = parts[1]
            target = int(parts[2])
            
            if f"{target}_{book_key}" in paid:
                return send(chat, "ℹ️ کتاب قبلاً ارسال شده.")
            
            paid.add(f"{target}_{book_key}")
            save_paid()
            send_doc(target, BOOKS[book_key]['full'], f"ممنون از خریدت! 🎉 {BOOKS[book_key]['title']} اینجاست.")
            send(chat, f"✅ کتاب برای {target} ارسال شد.")
        else:
            target = int(parts[1])
            send(target, "رسیدت تأیید نشد.")
            send(chat, f"❌ سفارش {target} رد شد.")

def handle(u):
    if "message" in u:
        on_message(u["message"])
    elif "callback_query" in u:
        on_callback(u["callback_query"])

if ADMIN == 0:
    print("⚠️ admin_id تنظیم نشده.")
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
