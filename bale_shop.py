import json, os, time, html, requests

# --- تنظیمات بله ---
TOKEN = "988968026:uaA12sIpwK-Y0ppyc-xF43sYx3RlnKsGidI"
PROVIDER_TOKEN = "WALLET-6zgxY6H2mYqSkFKq"
ADMIN = 2034888862
API = f"https://tapi.bale.ai/bot{TOKEN}"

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
        "اینجا کتاب‌هایی برای یادگیری آسان و بدون استرس داریم.\n"
        "همه محصولات <b>نمونه رایگان</b> دارن تا با خیال راحت انتخاب کنید.\n\n"
        "✅ <b>ضمانت بازگشت وجه:</b> اگر فایل خریداری‌شده دچار مشکل فنی بود، تا ۲۴ ساعت وجه شما بازگردانده می‌شود.\n\n"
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
        f"💰 قیمت: <b>{book['price_toman']:,} تومان</b>\n\n"
        f"{book.get('desc', '')}\n\n"
        f"📞 پشتیبانی: {CFG.get('support_phone', '')}\n"
        f"💬 {CFG.get('support_id', '')}"
    )
    send(chat, text, rows)

def send_invoice(chat, book_key):
    book = BOOKS[book_key]
    prices = [{"label": book['title'], "amount": book['price_toman'] * 10}]
    call("sendInvoice", chat_id=chat, title=book['title'], description=book.get('desc', '')[:255],
         payload=f"book_{book_key}", provider_token=PROVIDER_TOKEN, currency="IRR", prices=prices)

def on_message(m):
    chat = m["chat"]["id"]
    u = m.get("from", {})
    uid = u.get("id", 0)
    text = m.get("text", "")
    if text.startswith("/start"):
        return welcome(chat, uid)
    if text.startswith("/id"):
        return send(chat, f"آیدی عددی تو: <code>{uid}</code>")
    send(chat, "برای شروع /start رو بزن 🙂")

def on_callback(q):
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
        send_invoice(chat, data.split("_")[1])
    elif data.startswith("again_"):
        key = data.split("_")[1]
        if f"{uid}_{key}" in paid:
            send_doc(chat, BOOKS[key]['full'], "کتاب کامل 📥")

def handle_pre_checkout(q):
    call("answerPreCheckoutQuery", pre_checkout_query_id=q["id"], ok=True)

def handle_successful_payment(m):
    chat = m["chat"]["id"]
    uid = m["from"]["id"]
    payload = m["successful_payment"]["invoice_payload"]
    book_key = payload.split("_")[1]
    paid.add(f"{uid}_{book_key}")
    save_paid()
    send_doc(chat, BOOKS[book_key]['full'], "ممنون از خریدت! 🎉 کتاب کامل اینجاست.")
    send(ADMIN, f"✅ پرداخت موفق: {BOOKS[book_key]['title']} توسط {uid}")

def handle(u):
    if "message" in u:
        m = u["message"]
        if "successful_payment" in m:
            handle_successful_payment(m)
        else:
            on_message(m)
    elif "callback_query" in u:
        on_callback(u["callback_query"])
    elif "pre_checkout_query" in u:
        handle_pre_checkout(u["pre_checkout_query"])

print("Bale Shop Bot is running...")
offset = None
while True:
    try:
        r = requests.get(
            f"{API}/getUpdates",
            params={"timeout": 30, "offset": offset, "allowed_updates": ["message", "callback_query", "pre_checkout_query"]},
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
