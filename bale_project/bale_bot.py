import requests
import time

TOKEN = "988968026:8Ko2t261oghPkgl91l5Qqo0ylFhlFtBGRrs"
API = f"https://tapi.bale.ai/bot{TOKEN}"

offset = None
print("Bale bot is running...")
while True:
    try:
        r = requests.get(f"{API}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=40).json()
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            if "message" in u and u["message"].get("text") == "/start":
                chat_id = u["message"]["chat"]["id"]
                requests.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": "سلام! ربات بله من کار می‌کنه 🚀"})
    except Exception as e:
        print("خطا:", e)
        time.sleep(3)
