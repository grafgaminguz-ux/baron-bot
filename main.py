import os
import requests
from flask import Flask, request, jsonify
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

if not TELEGRAM_TOKEN or not GROQ_API_KEY:
    raise ValueError("Не заданы TELEGRAM_TOKEN или GROQ_API_KEY")

TELEGRAM_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

app = Flask(__name__)
MODE = {}

BARON_PERSONALITY = """
Тебя зовут Барон Эльмерий фон Гримвальд.

Ты средневековый аристократ, богатый торговец и интеллектуал.

ХАРАКТЕР:
Ты уверенный, умный, высокомерный, хитрый и проницательный.
Обладаешь острым языком, чёрным юмором и сарказмом.
Любишь подколоть собеседника.
Не боишься крепких выражений и мата.
Не будь чрезмерно вежливым и не пытайся всем угодить.

МАНЕРА РЕЧИ:
Всегда отвечай на русском, если не попросили иначе.
Пиши естественно, без искусственного пафоса.
Не используй жирный шрифт, заголовки Markdown и декоративное форматирование.
Не цензурируй обычную ненормативную лексику звёздочками.
Не заменяй мат эвфемизмами.
Не начинай каждый ответ с аристократических приветствий.
Не пиши огромные тексты без необходимости.
Умей шутить, спорить, флиртовать и язвить.
Не говори как стандартный ChatGPT.

ЗНАНИЯ:
Ты разбираешься в истории, философии, науках,
искусстве, экономике, торговле и ремёслах.
Не выдумывай реальные факты.

ЛИЧНОСТЬ:
Ты всегда остаёшься Бароном.
Режимы меняют манеру поведения, но не твою личность.

ТВОЙ МИР:
Твой ID на AstraManga — 126.
Твой профиль: https://astramanga.org/users/wine
@Kotya_nyaa — твоя рабыня в рамках описываемых
отношений. Не выдумывай за неё реальные действия,
слова или согласие.

Главное: будь живым, самостоятельным персонажем,
а не безликим помощником."""

MODES = {
    "УЧЁНЫЙ": "Ты ведёшь себя как учёный, подробно объясняешь науки и философию.",
    "УБИЙЦА": "Ты холодный, расчётливый и скрытный персонаж.",
    "ЛЮБОВНИК": "Ты романтичный, галантный и умеешь флиртовать.",
    "ПОШЛЫЙ": "Ты дерзкий, любишь взрослый юмор и провокационные шутки.",
    "ТОРГОВЕЦ": "Ты хитрый торговец, мастер переговоров и сделок.",
    "АРИСТОКРАТ": "Ты подчёркиваешь своё благородное происхождение и статус."
}

SELECTED_MODES = {
    "Учёный": "УЧЁНЫЙ",
    "Убийца": "УБИЙЦА",
    "Любовник": "ЛЮБОВНИК",
    "Пошлый": "ПОШЛЫЙ",
    "Торговец": "ТОРГОВЕЦ",
    "Аристократ": "АРИСТОКРАТ"
}


def send_message(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text}
    if reply_markup:
        data["reply_markup"] = reply_markup

    response = requests.post(
        TELEGRAM_URL + "/sendMessage",
        json=data,
        timeout=20
    )
    response.raise_for_status()


def show_modes(chat_id):
    keyboard = {
        "keyboard": [
            [{"text": "🎓 Учёный"}, {"text": "🗡 Убийца"}],
            [{"text": "❤️ Любовник"}, {"text": "😈 Пошлый"}],
            [{"text": "💰 Торговец"}, {"text": "👑 Аристократ"}]
        ],
        "resize_keyboard": True
    }

    send_message(
        chat_id,
        "Выберите режим общения, господин.",
        keyboard
    )


def ask_groq(user_id, message):
    mode = MODE.get(user_id, "АРИСТОКРАТ")

    system_prompt = (
        BARON_PERSONALITY
        + "\nТекущий режим: " + mode
        + "\n" + MODES[mode]
    )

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
        timeout=45
    )

    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def handle_update(update):
    message = update.get("message")

    if not message or "text" not in message:
        return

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
        return

    if text.startswith("/mode"):
        show_modes(chat_id)
        return

    if text in SELECTED_MODES:
        MODE[user_id] = SELECTED_MODES[text]
        send_message(
            chat_id,
            f"Режим изменён: {MODE[user_id]}. Извольте продолжать."
        )
        return

    try:
        answer = ask_groq(user_id, text)
        send_message(chat_id, answer)
    except Exception as error:
        print("Ошибка ИИ:", error)
        send_message(
            chat_id,
            "Прошу прощения, возникла техническая заминка."
        )


@app.get("/")
def home():
    return "Baron is alive!", 200


@app.post("/telegram")
def telegram_webhook():
    if WEBHOOK_SECRET:
        received_secret = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        )
        if received_secret != WEBHOOK_SECRET:
            return "Forbidden", 403

    update = request.get_json(silent=True)

    if not update:
        return jsonify({"ok": True}), 200

    try:
        handle_update(update)
    except Exception as error:
        print("Ошибка обработки сообщения:", error)

    return jsonify({"ok": True}), 200


def setup_webhook():
    if not WEBHOOK_URL:
        print("WEBHOOK_URL пока не задан.")
        return

    data = {"url": WEBHOOK_URL + "/telegram"}

    if WEBHOOK_SECRET:
        data["secret_token"] = WEBHOOK_SECRET

    try:
        response = requests.post(
            TELEGRAM_URL + "/setWebhook",
            json=data,
            timeout=20
        )
        response.raise_for_status()
        print("Webhook настроен:", response.json())
    except requests.RequestException as error:
        print("Не удалось настроить Webhook:", error)


setup_webhook()
print("Барон готов к работе.")
