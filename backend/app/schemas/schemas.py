from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.scan import InputType, RiskLabel


# ─── Auth ────────────────────────────────────────────────────────────────────

class NewPassword(BaseModel):
    password: str
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def confirm(cls, value, info):
        if value != info.data.get("password"):
            raise ValueError("Passwords must match")
        return value

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 bytes")
        if "\x00" in v:
            raise ValueError("Password cannot contain a null character")
        return v


class UserCreate(NewPassword):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100, pattern=r"\S")


class UserOut(BaseModel):
    picture: Optional[str] = None
    id: int
    email: str
    full_name: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ─── Analysis requests ───────────────────────────────────────────────────────

class MessageAnalyzeRequest(BaseModel):
    text: str
    source: Optional[str] = None  # sms, whatsapp, telegram, social


class URLAnalyzeRequest(BaseModel):
    url: str


class EmailAnalyzeRequest(BaseModel):
    sender: str
    subject: Optional[str] = None
    body: str


class UPIAnalyzeRequest(BaseModel):
    upi_id: Optional[str] = None
    request_text: Optional[str] = None
    amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    request_type: Optional[str] = None  # collect, pay


# ─── Analysis response ────────────────────────────────────────────────────────

class AnalysisResult(BaseModel):
    scan_id: int
    input_type: InputType
    risk_score: float           # 0-100
    risk_label: RiskLabel
    risk_percent: str           # "92%"
    flags: List[str]
    safe_flags: List[str]
    explanation: str
    recommendation: str
    features: Optional[Dict[str, Any]] = None
    ocr_text: Optional[str] = None
    decoded_value: Optional[str] = None


# ─── Dashboard ───────────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_scans: int
    scam_count: int
    safe_count: int
    scam_rate: float
    by_type: Dict[str, int]
    most_common_scam_type: Optional[str]


class MonthlyTrend(BaseModel):
    month: str
    scam_count: int
    safe_count: int


class RecentScan(BaseModel):
    id: int
    input_type: InputType
    preview: str
    risk_score: float
    risk_label: RiskLabel
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
