from sqlalchemy import Column, Integer, String, Float, JSON, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class InputType(str, enum.Enum):
    message = "message"
    url = "url"
    email = "email"
    screenshot = "screenshot"
    qr = "qr"
    upi = "upi"


class RiskLabel(str, enum.Enum):
    safe = "safe"
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Scan(Base):
    __tablename__ = "scans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    input_type = Column(Enum(InputType), nullable=False, index=True)
    raw_input = Column(Text, nullable=True)       # text input (message, url, email body)
    risk_score = Column(Float, nullable=False)    # 0-100
    risk_label = Column(Enum(RiskLabel), nullable=False, index=True)

    flags = Column(JSON, default=list)            # list of flagged indicator strings
    explanation = Column(Text, nullable=True)
    features = Column(JSON, default=dict)         # raw extracted features
    ocr_text = Column(Text, nullable=True)        # for screenshot scans
    decoded_value = Column(String, nullable=True) # for QR scans

    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    user = relationship("User", back_populates="scans")
