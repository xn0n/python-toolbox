import asyncio
import os
import sys
import httpx
from dotenv import load_dotenv
from models import TenderItem, AuditResult, RiskLevel
from auditor import TenderAuditor

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

load_dotenv()

ALERT_BOT_TOKEN = os.getenv("ALERT_BOT_TOKEN", "").strip()
TARGET_CHAT_ID = os.getenv("TARGET_CHAT_ID", "").strip()

async def send_b2b_alert(tender: TenderItem, audit: AuditResult):
    icon_map = {
        RiskLevel.LOW: "[LOW] ",
        RiskLevel.MEDIUM: "[MEDIUM] ",
        RiskLevel.HIGH: "[HIGH] ",
        RiskLevel.CRITICAL: "[CRITICAL] "
    }
    risk_icon = icon_map.get(audit.risk_level, "[INFO] ")

    flags_text = "\n".join([f"  • {f}" for f in audit.anti_fraud_flags]) if audit.anti_fraud_flags else "  • Ловушек не выявлено"
    risks_text = "\n".join([f"  • {r}" for r in audit.execution_risks]) if audit.execution_risks else "  • Стандартные условия контракта"

    message = (
        f"{risk_icon} <b>TENDER COMPLIANCE AUDIT | {audit.risk_level.value}</b>\n\n"
        f"<b>Лот:</b> {tender.title}\n"
        f"<b>Заказчик:</b> {tender.customer}\n"
        f"<b>НМЦК:</b> <code>{tender.price:,.2f} {tender.currency}</code> ({tender.law})\n"
        f"<b>Заточка под поставщика:</b> {'[!] ДА (ВЫСОКАЯ ВЕРОЯТНОСТЬ)' if audit.vendor_lock_detected else 'Нет явных признаков'}\n\n"
        f"<b>Стоп-факторы и ловушки ТЗ:</b>\n{flags_text}\n\n"
        f"<b>Риски исполнения:</b>\n{risks_text}\n\n"
        f"<b>Потенциал маржи:</b> {audit.margin_potential}\n"
        f"<b>Рекомендованный дисконт:</b> {audit.recommended_bid_discount}\n\n"
        f"<b>Вердикт аналитика:</b>\n<i>{audit.action_summary}</i>\n\n"
        f"Ссылка: {tender.url}"
    )

    if not ALERT_BOT_TOKEN or not TARGET_CHAT_ID:
        print("\n" + "=" * 60)
        print("[!] B2B ALERT PREVIEW (консольный вывод):")
        clean_preview = (
            message.replace("<b>", "")
            .replace("</b>", "")
            .replace("<i>", "")
            .replace("</i>", "")
            .replace("<code>", "")
            .replace("</code>", "")
        )
        print(clean_preview)
        print("=" * 60 + "\n")
        return

    url = f"https://api.telegram.org/bot{ALERT_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TARGET_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 200:
                print(f"[+] Алерт по лоту {tender.tender_id} успешно доставлен в Telegram.")
            else:
                print(f"[-] Ошибка отправки в TG: HTTP {resp.status_code}")
    except Exception as err:
        print(f"[-] Сбой соединения с Telegram API: {err}")

async def run_pipeline():
    print("[*] Инициализация Tender AI B2B Auditor...")
    auditor = TenderAuditor()

    feed_sample = [
        TenderItem(
            tender_id="0373200000126000451",
            law="44-ФЗ",
            title="Поставка серверного оборудования и СХД для нужд ведомства",
            price=14500000.0,
            customer="ГКУ 'Центр Информационных Технологий'",
            region="Москва",
            publish_date="2026-09-26",
            deadline_date="2026-09-28",
            url="https://zakupki.gov.ru/epz/order/notice/ea20/view/common-info.html?regNumber=0373200000126000451",
            raw_requirements=(
                "Поставка серверов архитектуры x86. Совместимость с закрытым дистрибутивом ОС без эквивалентов. "
                "Срок поставки — 3 рабочих дня с даты заключения контракта. "
                "Штрафные санкции: неустойка 2% в день от цены контракта за каждый день просрочки. "
                "Оплата по факту подписания акта приемки в течение 90 дней."
            )
        ),
        TenderItem(
            tender_id="0173200001426000109",
            law="223-ФЗ",
            title="Оказание услуг по технической поддержке и модернизации IT-инфраструктуры",
            price=4200000.0,
            customer="ПАО 'ЭнергоСеть'",
            region="Санкт-Петербург",
            publish_date="2026-09-20",
            deadline_date="2026-10-05",
            url="https://zakupki.gov.ru/epz/order/notice/ea20/view/common-info.html?regNumber=0173200001426000109",
            raw_requirements=(
                "Обеспечение бесперебойного функционирования виртуализации, баз данных PostgreSQL и Kubernetes. "
                "График оказания услуг: 12 месяцев. Ежемесячное актирование и оплата в течение 7 банковских дней. "
                "Требуется наличие сертифицированных специалистов по Linux. Обеспечение заявки 1%, обеспечение контракта 5%."
            )
        )
    ]

    print(f"[+] Загружено {len(feed_sample)} тендеров для аудита.")
    for item in feed_sample:
        print(f"[*] Анализ лота {item.tender_id} [{item.price:,.0f} руб.]...")
        audit = await auditor.analyze(item)
        await send_b2b_alert(item, audit)

if __name__ == "__main__":
    asyncio.run(run_pipeline())
