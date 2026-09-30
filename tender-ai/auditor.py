import os
import json
import re
from datetime import datetime
from typing import Tuple, List
import httpx
from models import TenderItem, AuditResult, RiskLevel

class TenderAuditor:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip()
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    def heuristic_pre_audit(self, tender: TenderItem) -> Tuple[List[str], bool]:
        flags = []
        is_vendor_lock = False

        date_formats = ["%Y-%m-%d", "%d.%m.%Y", "%Y-%m-%dT%H:%M:%S"]
        pub_dt, ddl_dt = None, None

        for fmt in date_formats:
            try:
                if not pub_dt:
                    pub_dt = datetime.strptime(tender.publish_date.split("T")[0], fmt)
            except ValueError:
                pass
            try:
                if not ddl_dt:
                    ddl_dt = datetime.strptime(tender.deadline_date.split("T")[0], fmt)
            except ValueError:
                pass

        if pub_dt and ddl_dt:
            delta_days = (ddl_dt - pub_dt).days
            if delta_days <= 3 and tender.price > 1_000_000:
                flags.append(f"Аномально короткий срок подачи ({delta_days} дн.) при сумме {tender.price:,.0f} руб.")
                is_vendor_lock = True
            elif delta_days <= 5 and tender.price > 10_000_000:
                flags.append(f"Критический признак заточки: срок подачи {delta_days} дн. на крупную сумму.")
                is_vendor_lock = True

        lowered_text = tender.raw_requirements.lower()
        
        lock_markers = [
            (r"без\s+эквивалент", "Прямой запрет на эквиваленты"),
            (r"конкретный\s+производитель", "Фиксация конкретного вендора"),
            (r"неустойк[а-я]+\s+[1-5]%\s+в\s+день", "Драконовская неустойка выше ставки ЦБ"),
            (r"оплата\s+в\s+течение\s+(?:90|120|180)\s+дней", "Экстремальная отсрочка платежа")
        ]
        for pattern, label in lock_markers:
            if re.search(pattern, lowered_text):
                flags.append(label)
                is_vendor_lock = True

        return flags, is_vendor_lock

    async def analyze(self, tender: TenderItem) -> AuditResult:
        heuristic_flags, is_locked = self.heuristic_pre_audit(tender)

        if not self.api_key:
            risk = RiskLevel.CRITICAL if is_locked else (RiskLevel.HIGH if heuristic_flags else RiskLevel.LOW)
            return AuditResult(
                tender_id=tender.tender_id,
                risk_level=risk,
                vendor_lock_detected=is_locked,
                anti_fraud_flags=heuristic_flags,
                margin_potential="Средняя (30-40%)" if not is_locked else "Отрицательная (высокий риск штрафа)",
                execution_risks=["Требуется ручная проверка документации (LLM отключена)"] + heuristic_flags,
                action_summary=f"Предварительный скоринг: {'Осторожно, признаки заточки' if is_locked else 'Пригоден к участию'}.",
                recommended_bid_discount="3-5%" if not is_locked else "Не рекомендуется подаваться"
            )

        system_prompt = (
            "Ты — ведущий инженер по тендерному комплаенсу и антифроду госзакупок РФ (44-ФЗ и 223-ФЗ).\n"
            "Твоя задача: найти скрытые ловушки заказчика, признаки коррупционной заточки под своего поставщика, "
            "оценить реальную сложность исполнения и маржинальность.\n"
            "Ответ СТРОГО в формате валидного JSON со следующими полями:\n"
            "{\n"
            '  "risk_level": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",\n'
            '  "vendor_lock_detected": true | false,\n'
            '  "anti_fraud_flags": ["список обнаруженных ловушек"],\n'
            '  "margin_potential": "Низкая" | "Средняя" | "Высокая",\n'
            '  "execution_risks": ["список юридических или технических рисков"],\n'
            '  "action_summary": "краткий вывод для руководства",\n'
            '  "recommended_bid_discount": "процент или диапазон снижения"\n'
            "}"
        )

        user_content = (
            f"Лот: {tender.title}\n"
            f"Заказчик: {tender.customer}\n"
            f"НМЦК: {tender.price} {tender.currency}\n"
            f"Закон: {tender.law}\n"
            f"Сроки: публикация {tender.publish_date}, окончание {tender.deadline_date}\n"
            f"Эвристические стоп-факторы: {json.dumps(heuristic_flags, ensure_ascii=False)}\n"
            f"Выдержка из ТЗ:\n{tender.raw_requirements[:3000]}"
        )

        url = f"{self.base_url.rstrip('/')}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            "temperature": 0.1,
            "response_format": {"type": "json_object"}
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()

            raw_output = data["choices"][0]["message"]["content"] or "{}"
            parsed = json.loads(raw_output)

            combined_flags = list(set(heuristic_flags + parsed.get("anti_fraud_flags", [])))

            return AuditResult(
                tender_id=tender.tender_id,
                risk_level=RiskLevel(parsed.get("risk_level", "MEDIUM")),
                vendor_lock_detected=parsed.get("vendor_lock_detected", is_locked) or is_locked,
                anti_fraud_flags=combined_flags,
                margin_potential=parsed.get("margin_potential", "Средняя"),
                execution_risks=parsed.get("execution_risks", []),
                action_summary=parsed.get("action_summary", "Анализ завершен."),
                recommended_bid_discount=parsed.get("recommended_bid_discount", "По регламенту")
            )
        except Exception as err:
            return AuditResult(
                tender_id=tender.tender_id,
                risk_level=RiskLevel.HIGH,
                vendor_lock_detected=is_locked,
                anti_fraud_flags=heuristic_flags + [f"Ошибка LLM-анализатора: {str(err)}"],
                margin_potential="Не определена",
                execution_risks=["Сбой внешнего API анализатора"],
                action_summary="Требуется ручной аудит.",
                recommended_bid_discount="0%"
            )
