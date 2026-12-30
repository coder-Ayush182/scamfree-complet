from sqlalchemy import Column, ForeignKey, Integer, String
from app.core.database import Base


class GoogleIdentity(Base):
    __tablename__ = "google_identities"
    subject = Column(String(255), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)


class Grant(Base):
    """Only digests of random session and one-use credentials reach storage."""
    __tablename__ = "auth_grants"
    digest = Column(String(64), primary_key=True)
    purpose = Column(String(16), nullable=False)
    expires = Column(Integer, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    email = Column(String(320))
    name = Column(String(100))
    pending_hash = Column(String(100))

