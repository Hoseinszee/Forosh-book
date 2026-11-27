import json, os, time, html, requests

CFG = json.load(open("config.json", encoding="utf-8"))
TOKEN = CFG["token"]
ADMIN = int(CFG["admin_id"])
API = f"https://api.telegram.org/bot{TOKEN}"
BOOK, SAMPLE, PAID_FILE = "book.pdf", "sample.pdf", "paid.json"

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
    rows = [[{"text": "📖 نمونه‌ی رایگان", "callback_data": "sample"}]]
    if uid in paid:
        rows.append([{"text": "📥 دریافت دوباره‌ی کتاب", "callback_data": "again"}])
    else:
        rows.append([{"text": "🛒 خرید نسخه‌ی کامل", "callback_data": "buy"}])
    send(chat, "سلام! 👋\nکتاب «پول‌ساز با هوش مصنوعی»: راهنمای تصویری و قدم‌به‌قدم، با کلی شوخی.\n"
               "اول نمونه‌ی رایگان رو ببین، بعد اگه خوشت اومد نسخه‌ی کامل رو بگیر.\n\n"
               "در صورت بروز مشکل یا نارضایتی به پشتیبانی پیام بدید:\n@Hoseinsze", rows)


def show_methods(chat):
    send(chat, f"قیمت نسخه‌ی کامل: <b>{CFG['price_toman']:,} تومان</b> یا <b>{CFG['price_ton']} TON</b>\n\nروش پرداخت رو انتخاب کن:",
         [[{"text": "💳 کارت‌به‌کارت", "callback_data": "card"}],
          [{"text": "💎 پرداخت با TON", "callback_data": "ton"}]])


def pay_card(chat, uid):
    waiting[uid] = "card"
    send(chat, f"💳 مبلغ <b>{CFG['price_toman']:,} تومان</b> رو به این کارت واریز کن:\n\n"
               f"<code>{CFG['card_number']}</code>\nبه نام: {html.escape(CFG['card_owner'])}\n\n"
               "بعد از واریز، <b>عکس رسید</b> رو همین‌جا بفرست. بعد از بررسی، کتاب برات ارسال می‌شه.")


def pay_ton(chat, uid):
    waiting[uid] = "ton"
    send(chat, f"💎 مقدار <b>{CFG['price_ton']} TON</b> رو به این آدرس بفرست:\n\n"
               f"<code>{CFG['ton_wallet']}</code>\n\nتو بخش کامنت (Memo) این کد رو بنویس:\n"
               f"<code>book-{uid}</code>\n\n"
               "بعد از ارسال، <b>اسکرین‌شات تراکنش</b> یا هش تراکنش رو همین‌جا بفرست.")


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
        method = waiting.pop(uid)
        call("forwardMessage", chat_id=ADMIN, from_chat_id=chat, message_id=m["message_id"])
        name = html.escape(u.get("first_name", ""))
        un = "@" + u["username"] if u.get("username") else "بدون یوزرنیم"
        send(ADMIN, f"🧾 سفارش جدید\nکاربر: {name} ({html.escape(un)})\nآیدی: <code>{uid}</code>\n"
                    f"روش: {'کارت‌به‌کارت' if method == 'card' else 'TON'}",
             [[{"text": "✅ تأیید و ارسال کتاب", "callback_data": f"ok:{uid}"},
               {"text": "❌ رد", "callback_data": f"no:{uid}"}]])
        return send(chat, "رسیدت دریافت شد ✅ بعد از بررسی، کتاب برات ارسال می‌شه.\n\nدر صورت بروز مشکل به پشتیبانی پیام بدید: @Hoseinsze\n\nدر صورت بروز مشکل به پشتیبانی پیام بدید: @Hoseinsze")
    send(chat, "برای شروع /start رو بزن 🙂")


def on_callback(q):
    data = q["data"]
    uid = q["from"]["id"]
    chat = q["message"]["chat"]["id"]
    call("answerCallbackQuery", callback_query_id=q["id"])
    if data == "sample":
        send_doc(chat, SAMPLE, "نمونه‌ی رایگان 📖")
    elif data == "buy":
        show_methods(chat)
    elif data == "card":
        pay_card(chat, uid)
    elif data == "ton":
        pay_ton(chat, uid)
    elif data == "again" and uid in paid:
        send_doc(chat, BOOK, "کتاب کامل 📥")
    elif data.startswith(("ok:", "no:")):
        if uid != ADMIN:
            return
        action, target = data.split(":")
        target = int(target)
        if action == "ok":
            if target in paid:
                return send(chat, "ℹ️ کتاب قبلاً برای این کاربر ارسال شده.")
            paid.add(target)
            save_paid()
            send_doc(target, BOOK, "ممنون از خریدت! 🎉 کتاب کامل اینجاست.")
            send(chat, f"✅ کتاب برای {target} ارسال شد.")
        else:
            send(target, "رسیدت تأیید نشد. اگه اشتباهی شده، با /start دوباره شروع کن و رسید درست رو بفرست.")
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
EOF


