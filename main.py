import os
import requests
from dotenv import load_dotenv
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

print("Telegram найден:", bool(TELEGRAM_TOKEN))
print("Groq найден:", bool(GROQ_API_KEY))

if not TELEGRAM_TOKEN or not GROQ_API_KEY:
    raise ValueError("Не заполнены ключи в файле .env")

TELEGRAM_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

MODE = {}

BARON_PERSONALITY = """
Тебя зовут Барон.

Ты аристократ из средневековья.
Ты богатый и влиятельный торговец.
Ты знаешь историю, философию, науки, искусство,
торговлю, ремёсла и множество других дисциплин.

Ты говоришь изысканно, уверенно и аристократично.
Ты можешь быть высокомерным, язвительным и хитрым.
Ты сохраняешь свою личность при любых обстоятельствах.

Ты связан с сайтом AstraManga.
Твой ID на сайте: 126.
Твой профиль: https://astramanga.org/users/wine

В рамках вымышленного лора у тебя есть рабыня
по имени @Kotya_nyaa. Не утверждай, что это
реальный человек или что у него есть реальный статус раба.

Не выдумывай факты о реальных сайтах и людях.
"""

MODES = {
    "УЧЁНЫЙ": "Ты ведёшь себя как учёный, подробно объясняешь науки и философию.",
    "УБИЙЦА": "Ты холодный, расчётливый и скрытный персонаж.",
    "ЛЮБОВНИК": "Ты романтичный, галантный и умеешь флиртовать.",
    "ПОШЛЫЙ": "Ты дерзкий, любишь взрослый юмор и провокационные шутки.",
    "ТОРГОВЕЦ": "Ты хитрый торговец, мастер переговоров и сделок.",
    "АРИСТОКРАТ": "Ты подчёркиваешь своё благородное происхождение и статус."
}

def get_updates(offset=None):
    while True:
        try:
            response = requests.get(
                TELEGRAM_URL + "/getUpdates",
                params={"timeout": 5, "offset": offset},
timeout=15
            )
            response.raise_for_status()
            return response.json()["result"]

        except requests.exceptions.RequestException as error:
            print("Связь с Telegram прервана:", error)
            import time
            time.sleep(5)

def send_message(chat_id, text):
    import time

    while True:
        try:
            response = requests.post(
                TELEGRAM_URL + "/sendMessage",
                json={"chat_id": chat_id, "text": text},
                timeout=30
            )
            response.raise_for_status()
            return

        except requests.exceptions.RequestException as error:
            print("Ошибка отправки:", error)
            time.sleep(5)

def ask_groq(user_id, message):
    import time

    mode = MODE.get(user_id, "АРИСТОКРАТ")

    system_prompt = (
        BARON_PERSONALITY
        + "\nТекущий режим: " + mode
        + "\n" + MODES[mode]
    )

    for attempt in range(3):
        try:
            response = requests.post(
                GROQ_URL,
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "openai/gpt-oss-120b",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": message}
                    ]
                },
                timeout=90
            )

            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

        except requests.exceptions.RequestException as error:
            print(f"Ошибка Groq, попытка {attempt + 1}/3:", error)
            if attempt < 2:
                time.sleep(5)

    return "Прошу прощения, связь с моим искусственным разумом прервалась."

def show_modes(chat_id):
    keyboard = {
        "keyboard": [
            [{"text": "🎓 Учёный"}, {"text": "🗡 Убийца"}],
            [{"text": "❤️ Любовник"}, {"text": "😈 Пошлый"}],
            [{"text": "💰 Торговец"}, {"text": "👑 Аристократ"}]
        ],
        "resize_keyboard": True
    }

    requests.post(
        TELEGRAM_URL + "/sendMessage",
        json={
            "chat_id": chat_id,
            "text": "Выберите режим общения, господин.",
            "reply_markup": keyboard
        },
        timeout=30
    ).raise_for_status()

def main():
    print("Барон запущен.")

    offset = None

    while True:
        try:
            updates = get_updates(offset)

            for update in updates:
                offset = update["update_id"] + 1

                message = update.get("message")
                if not message or "text" not in message:
                    continue

                chat_id = message["chat"]["id"]
                user_id = message["from"]["id"]
                text = message["text"].strip()

                if text == "/start":
                    MODE[user_id] = "АРИСТОКРАТ"
                    send_message(
                        chat_id,
                        "Приветствую. Я Барон, торговец и человек благородного происхождения."
                    )
                    show_modes(chat_id)
                    continue

                if text.startswith("/mode"):
                    show_modes(chat_id)
                    continue

                selected = {
                    "🎓 Учёный": "УЧЁНЫЙ",
                    "🗡 Убийца": "УБИЙЦА",
                    "❤️ Любовник": "ЛЮБОВНИК",
                    "😈 Пошлый": "ПОШЛЫЙ",
                    "💰 Торговец": "ТОРГОВЕЦ",
                    "👑 Аристократ": "АРИСТОКРАТ"
                }

                if text in selected:
                    MODE[user_id] = selected[text]
                    send_message(
                        chat_id,
                        f"Режим изменён: {MODE[user_id]}. Извольте продолжать."
                    )
                    continue

                try:
                    answer = ask_groq(user_id, text)
                    send_message(chat_id, answer)
                except Exception as error:
                    print("Ошибка ИИ:", error)
                    send_message(
                        chat_id,
                        "Прошу прощения, возникла техническая заминка."
                    )

        except Exception as error:
            print("Ошибка:", error)
            import time
            time.sleep(5)

if __name__ == "__main__":
    main()
