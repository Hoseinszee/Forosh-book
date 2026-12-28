import json, os, time, html, requests

TOKEN = "8980741001:AAHLRlmMluB0UYJOxGL0aLj1vQ2_O3vDGMM"
ADMIN = 252750851
API = f"https://api.telegram.org/bot{TOKEN}"

CFG = json.load(open("config.json", encoding="utf-8"))
BOOKS = json.load(open("books.json", encoding="utf-8"))
PAID_FILE = "paid.json"

paid = set(json.load(open(PAID_FILE))) if os.path.exists(PAID_FILE) else set()
waiting = {}

def save_paid():
    json.dump(sorted(paid), open(PAID_FILE, "w"))

def call(method, **p):
    try:
        r = requests.post(f"{API}/{method}", json=p, timeout=60)
        data = r.json()
        if not data.get("ok"):
            print(f"API error in {method}:", data)
        return data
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
            r = requests.post(f"{API}/sendDocument",
                              data={"chat_id": chat, "caption": caption},
                              files={"document": f}, timeout=180)
            data = r.json()
            if not data.get("ok"):
                print("sendDocument error:", data)
    except Exception as e:
        print("doc error:", e)

def welcome(chat, uid):
    text = (
        "سلام! 👋 به فروشگاه کتاب ما خوش آمدید.\n\n"
        "🌟 <b>«اعتماد ساختنی است؛ ما قدم به قدم کنار شما هستیم.»</b>\n\n"
        "اینجا کتاب‌هایی برای یادگیری آسان و بدون استرس داریم؛ "
        "مخصوص افرادی که با ADHD دست و پنجه نرم می‌کنند یا افراد مسن.\n"
        "همه محصولات <b>نمونه رایگان</b> دارن تا با خیال راحت انتخاب کنید.\n\n"
        "✅ <b>ضمانت بازگشت وجه:</b> اگر فایل خریداری‌شده دچار مشکل فنی بود، تا ۲۴ ساعت وجه شما بازگردانده می‌شود.\n\n"
        "در صورت هرگونه سوال:\n"
        f"📞 {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}\n\n"
        "لطفاً محصول مورد نظر خود را انتخاب کنید:"
    )
    rows = [[{"text": f"📚 {book['title']}", "callback_data": f"book_{key}"}]
            for key, book in BOOKS.items()]
    send(chat, text, rows)

def show_book_menu(chat, uid, book_key):
    book = BOOKS[book_key]
    rows = [
        [{"text": "📖 نمونه‌ی رایگان (ببینید و مقایسه کنید)", "callback_data": f"sample_{book_key}"}],
        [{"text": f"🛒 خرید نسخه کامل ({book['price_toman']:,} تومان)", "callback_data": f"buy_{book_key}"}]
    ]
    if f"{uid}_{book_key}" in paid:
        rows[1] = [{"text": "📥 دریافت دوباره (خریداری شده)", "callback_data": f"again_{book_key}"}]

    text = (
        f"<b>{book['title']}</b>\n\n"
        f"💰 قیمت: <b>{book['price_toman']:,} تومان</b> یا <b>{book['price_ton']} TON</b>\n\n"
        f"{book.get('desc', '')}\n\n"
        f"📞 پشتیبانی: {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text, rows)

def show_methods(chat, book_key):
    book = BOOKS[book_key]
    text = (
        f"قیمت نسخه‌ی کامل: <b>{book['price_toman']:,} تومان</b> یا <b>{book['price_ton']} TON</b>\n\n"
        "روش پرداخت رو انتخاب کن:\n"
        "🔒 <b>ضمانت:</b> در صورت خرابی فایل تا ۲۴ ساعت وجه شما بازگردانده می‌شود."
    )
    send(chat, text,
         [[{"text": "💳 کارت‌به‌کارت", "callback_data": f"card_{book_key}"}],
          [{"text": "💎 پرداخت با TON", "callback_data": f"ton_{book_key}"}]])

def pay_card(chat, uid, book_key):
    waiting[uid] = f"card_{book_key}"
    book = BOOKS[book_key]
    text = (
        f"💳 مبلغ <b>{book['price_toman']:,} تومان</b> رو به این کارت واریز کن:\n\n"
        f"<code>{CFG['card_number']}</code>\nبه نام: {html.escape(CFG['card_owner'])}\n\n"
        "بعد از واریز، <b>عکس رسید</b> رو همین‌جا بفرست.\n\n"
        "✅ <b>ضمانت بازگشت وجه:</b> اگر فایل مشکل فنی داشت، تا ۲۴ ساعت پول شما برمی‌گردد.\n\n"
        "🔒 پشتیبانی:\n"
        f"📞 {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text)

def pay_ton(chat, uid, book_key):
    waiting[uid] = f"ton_{book_key}"
    book = BOOKS[book_key]
    text = (
        f"💎 مقدار <b>{book['price_ton']} TON</b> رو به این آدرس بفرست:\n\n"
        f"<code>{CFG['ton_wallet']}</code>\n\n"
        "بعد از ارسال، <b>اسکرین‌شات</b> رو بفرست.\n\n"
        "✅ <b>ضمانت بازگشت وجه:</b> در صورت مشکل فنی، تا ۲۴ ساعت وجه بازگردانده می‌شود.\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text)

def on_message(m):
    chat = m["chat"]["id"]
    u = m.get("from", {})
    uid = u.get("id", 0)
    text = m.get("text", "")
    if text.startswith("/start"):
        return welcome(chat, uid)
    if text.startswith("/id"):
        return send(chat, f"آیدی عددی تو: <code>{uid}</code>")
    if uid in waiting and (m.get("photo") or m.get("document") or text):
        method_status = waiting.pop(uid)
        parts = method_status.split("_")
        book_key = parts[1] if len(parts) > 1 else "ai"
        method = parts[0]
        call("forwardMessage", chat_id=ADMIN, from_chat_id=chat, message_id=m["message_id"])
        name = html.escape(u.get("first_name", ""))
        un = "@" + u["username"] if u.get("username") else "بدون یوزرنیم"
        title = BOOKS[book_key]['title']
        send(ADMIN,
             f"🧾 سفارش جدید\n{title}\nکاربر: {name} ({html.escape(un)})\nآیدی: <code>{uid}</code>\n"
             f"روش: {'کارت‌به‌کارت' if method == 'card' else 'TON'}",
             [[{"text": "✅ تأیید و ارسال", "callback_data": f"ok:{book_key}:{uid}"},
               {"text": "❌ رد", "callback_data": f"no:{uid}"}]])
        return send(chat, "رسیدت دریافت شد ✅ در انتظار تایید ادمین.")
    send(chat, "برای شروع /start رو بزن 🙂")

def on_callback(q):
    print("CALLBACK RECEIVED:", q)
    data = q["data"]
    uid = q["from"]["id"]
    chat = q["message"]["chat"]["id"]
    call("answerCallbackQuery", callback_query_id=q["id"])

    if data.startswith("book_"):
        show_book_menu(chat, uid, data.split("_")[1])
    elif data.startswith("sample_"):
        key = data.split("_")[1]
        send_doc(chat, BOOKS[key]['sample'], f"نمونه‌ی رایگان {BOOKS[key]['title']} 📖")
    elif data.startswith("buy_"):
        show_methods(chat, data.split("_")[1])
    elif data.startswith("card_"):
        pay_card(chat, uid, data.split("_")[1])
    elif data.startswith("ton_"):
        pay_ton(chat, uid, data.split("_")[1])
    elif data.startswith("again_"):
        key = data.split("_")[1]
        if f"{uid}_{key}" in paid:
            send_doc(chat, BOOKS[key]['full'], "کتاب کامل 📥")
    elif data.startswith("ok:"):
        if uid != ADMIN: return
        _, key, target = data.split(":")
        target = int(target)
        if f"{target}_{key}" in paid:
            return send(chat, "ℹ️ قبلاً ارسال شده.")
        paid.add(f"{target}_{key}")
        save_paid()
        send_doc(target, BOOKS[key]['full'], "ممنون از خریدت! 🎉")
        send(chat, "✅ ارسال شد.")
    elif data.startswith("no:"):
        if uid != ADMIN: return
        target = int(data.split(":")[1])
        send(target, "رسیدت تأیید نشد.")
        send(chat, "❌ رد شد.")

def handle(u):
    if "message" in u: on_message(u["message"])
    elif "callback_query" in u: on_callback(u["callback_query"])

print("Telegram Shop Bot is running...")
offset = None
while True:
    try:
        r = requests.get(
            f"{API}/getUpdates",
            params={"timeout": 30, "offset": offset, "allowed_updates": ["message", "callback_query"]},
            timeout=40
        ).json()
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            try:
                handle(u)
            except Exception as e:
                print("handler error:", e)
    except Exception as e:
        print("network error:", e)
        time.sleep(3)
