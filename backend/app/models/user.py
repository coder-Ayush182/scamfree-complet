from sqlalchemy import Column, ForeignKey, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class GooglePhoto(Base):
    __tablename__ = "google_photos"
    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    url = Column(String(2048), nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    photo = relationship(GooglePhoto, uselist=False, lazy="joined", cascade="all, delete-orphan")

    @property
    def picture(self):
        return self.photo.url if self.photo else None

    scans = relationship("Scan", back_populates="user")
