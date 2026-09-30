from enum import Enum
from typing import List
from dataclasses import dataclass, field

class RiskLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

@dataclass
class TenderItem:
    tender_id: str
    law: str  # 44-ФЗ, 223-ФЗ
    title: str
    price: float
    currency: str = "RUB"
    customer: str = ""
    region: str = ""
    publish_date: str = ""
    deadline_date: str = ""
    url: str = ""
    raw_requirements: str = ""

@dataclass
class AuditResult:
    tender_id: str
    risk_level: RiskLevel
    vendor_lock_detected: bool
    anti_fraud_flags: List[str] = field(default_factory=list)
    margin_potential: str = "Средняя"
    execution_risks: List[str] = field(default_factory=list)
    action_summary: str = ""
    recommended_bid_discount: str = ""
