"""Telegram polling worker. Python 3.11+, standard library only."""
import json
import os
import re
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from http.client import HTTPException


def api(method, **params):
    token = next((os.environ[k].strip() for k in
                  ("BOT_TOKEN", "TELEGRAM_BOT_TOKEN", "TELEGRAM_TOKEN", "TOKEN")
                  if os.getenv(k, "").strip()), "")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        raise SystemExit("Проверьте переменную BOT_TOKEN в настройках хостинга.")
    req = Request(f"https://api.telegram.org/bot{token}/{method}",
                  data=json.dumps(params).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=45) as response:
        return json.load(response)["result"]


def handle(event):
    msg = event.get("message", {})
    chat = msg.get("chat", {})
    if chat.get("type") != "private" or not msg.get("text"):
        return
    reply = {
        "Каталог": "Каталог NeuroKey скоро откроется. Подписки пока недоступны.",
        "Помощь": "Нажмите «Каталог», чтобы проверить доступность подписок. Команда /start открывает главное меню.",
    }.get(msg["text"], "Привет! Это NeuroKey — магазин подписок на нейросети. Выберите раздел в меню ниже.")
    api("sendMessage", chat_id=chat["id"], text=reply,
        reply_markup={"keyboard": [["Каталог", "Помощь"]], "resize_keyboard": True})


def main():
    offset = 0
    ready = False
    while True:
        try:
            if not ready:
                bot = api("getMe")
                if bot["username"].lower() not in ("neur0key_bot", "neurokey_bot"):
                    raise SystemExit("Токен другого бота. Проверьте Bot Token.")
                if api("getWebhookInfo").get("url"):
                    raise SystemExit("Активен webhook. Отключите его в прежнем сервисе.")
                print("NeuroKey запущен @" + bot["username"], flush=True)
                ready = True
            for event in api("getUpdates", offset=offset, timeout=25, allowed_updates=["message"]):
                try:
                    handle(event)
                except HTTPError as exc:
                    if exc.code not in (400, 403):
                        raise
                    print("Сообщение не доставлено", exc.code, flush=True)
                offset = event["update_id"] + 1
        except HTTPError as exc:
            if exc.code in (401, 404):
                raise SystemExit("Проверьте Bot Token.") from None
            if exc.code == 409:
                raise SystemExit("Конфликт. Остановите вторую копию бота и проверьте webhook.") from None
            delay = int(exc.headers.get("Retry-After", "30")) if exc.code == 429 else 5
            print("Telegram HTTP", exc.code, flush=True)
            time.sleep(delay)
        except (URLError, OSError, HTTPException, ValueError):
            print("Ошибка связи с Telegram. Повтор через 5 секунд.", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
