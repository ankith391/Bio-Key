import requests

TELEGRAM_TOKEN = "8014618311:AAHQb8Kzd4mjEejcilw0sLfDkrmOuSNhxyo"
TELEGRAM_CHAT_ID = "1986033285"

def send_telegram(msg):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    data = {"chat_id": TELEGRAM_CHAT_ID, "text": msg}
    r = requests.post(url, data=data)
    print("Status:", r.status_code)
    print("Response:", r.text)

send_telegram("📢 Telegram Test Message: Security System Working!")