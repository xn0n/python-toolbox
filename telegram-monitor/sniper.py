import asyncio
import os
import re
import aiohttp
from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.errors import FloodWaitError

load_dotenv()

API_ID = int(os.getenv("TG_API_ID", "0"))
API_HASH = os.getenv("TG_API_HASH", "")
ALERT_BOT_TOKEN = os.getenv("ALERT_BOT_TOKEN", "")
TARGET_CHAT_ID = os.getenv("TARGET_CHAT_ID", "")

CHANNELS_FILE = "channels.txt"

KEYWORDS = [
    r"нужен\s+бот",
    r"написать\s+скрипт",
    r"парсинг",
    r"спарсить",
    r"доработать",
    r"исправить\s+баг",
    r"тз",
    r"бюджет",
    r"разработчик",
    r"python",
    r"телеграм\s+бот",
    r"скрипт",
    r"автоматизац"
]

STOPWORDS = [
    r"ищу\s+работу",
    r"резюме",
    r"портфолио",
    r"предлагаю\s+услуги",
    r"опыт\s+работы",
    r"скидки",
    r"казино",
    r"крипта",
    r"сигналы",
    r"вакансия"
]

compiled_keywords = [re.compile(kw, re.IGNORECASE) for kw in KEYWORDS]
compiled_stopwords = [re.compile(sw, re.IGNORECASE) for sw in STOPWORDS]

def get_target_chats():
    if not os.path.exists(CHANNELS_FILE):
        default_pool = [
            "freelance_rabota",
            "tlgrm_freelance",
            "it_freelance_orders",
            "freelancehunt_orders",
            "zakazy_freelance_it",
            "dev_orders"
        ]
        with open(CHANNELS_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(default_pool))
        return set(default_pool)

    with open(CHANNELS_FILE, "r", encoding="utf-8") as f:
        chats = set()
        for line in f:
            item = line.strip().lstrip("@")
            if item and not item.startswith("#"):
                chats.add(item.lower())
        return chats

TARGET_CHATS = get_target_chats()

client = TelegramClient("sniper_session", API_ID, API_HASH)

async def send_tg_alert(text: str):
    url = f"https://api.telegram.org/bot{ALERT_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TARGET_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                return resp.status == 200
    except Exception:
        return False

@client.on(events.NewMessage())
async def incoming_message_handler(event):
    try:
        chat = await event.get_chat()
    except Exception:
        return

    chat_username = (getattr(chat, "username", None) or "").lower()
    chat_id_str = str(event.chat_id)

    if chat_username not in TARGET_CHATS and chat_id_str not in TARGET_CHATS:
        return

    text = event.raw_text or ""
    if len(text) < 15:
        return

    for sw in compiled_stopwords:
        if sw.search(text):
            return

    matched = [kw.pattern for kw in compiled_keywords if kw.search(text)]
    if not matched:
        return

    try:
        sender = await event.get_sender()
    except Exception:
        sender = None

    sender_username = getattr(sender, "username", None)
    sender_id = getattr(sender, "id", None)
    chat_title = getattr(chat, "title", chat_username or "Канал/Чат")

    contact = f"https://t.me/{sender_username}" if sender_username else f"tg://user?id={sender_id}"
    msg_link = f"https://t.me/{chat_username}/{event.id}" if chat_username else ""

    quick_reply = "«Привет. По твоему запросу: готов взять прямо сейчас, сделаю за пару часов. Опыт есть, давай детали.»"

    alert = (
        f"🎯 <b>ЗАКАЗ ОБНАРУЖЕН</b>\n"
        f"<b>Источник:</b> {chat_title}\n"
        f"<b>Ключи:</b> <code>{', '.join(matched)}</code>\n"
        f"<b>Заказчик:</b> <a href=\"{contact}\">Написать в ЛС</a>\n"
    )
    if msg_link:
        alert += f"<b>Ссылка на пост:</b> <a href=\"{msg_link}\">Открыть</a>\n"

    alert += f"\n<b>Суть:</b>\n<i>{text[:600]}</i>\n"
    alert += f"\n<b>Шаблон отклика:</b>\n<code>{quick_reply}</code>"

    await send_tg_alert(alert)

async def main():
    if not API_ID or not API_HASH:
        print("[-] Ошибка: TG_API_ID или TG_API_HASH не заданы в .env")
        return
    if not ALERT_BOT_TOKEN or not TARGET_CHAT_ID:
        print("[-] Ошибка: ALERT_BOT_TOKEN или TARGET_CHAT_ID не заданы в .env")
        return

    print(f"[*] Снайпер запущен. Загружено источников: {len(TARGET_CHATS)}")
    try:
        await client.start()
        print("[+] Авторизация успешна. Ожидание лидов...")
        await client.run_until_disconnected()
    except FloodWaitError as e:
        print(f"[-] Флудвейт от Telegram на {e.seconds} секунд.")
    except Exception as err:
        print(f"[-] Ошибка рантайма: {err}")

if __name__ == "__main__":
    asyncio.run(main())
