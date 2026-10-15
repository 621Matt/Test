from sql.database import Base
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Time,
    Text,
)
from sqlalchemy.orm import relationship
from datetime import time

class Accounts(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), index=True, unique=True)
    email = Column(String(50), index=True, unique=True)
    password = Column(String(255), nullable=False, index=True)

    # relationships
    calendar_objects = relationship("Calendar_Object", back_populates="owner",cascade="all, delete-orphan")
    notification_preference = relationship(
        "NotificationPreference",
        back_populates="owner",
        cascade="all, delete-orphan",
        uselist=False,
    )
    notification_deliveries = relationship(
        "NotificationDelivery",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    email_verification_tokens = relationship(
        "EmailVerificationToken",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class Calendar_Object(Base):
    __tablename__ = "calendar_objects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), index=True)
    start_time = Column(DateTime, index=True)
    end_time = Column(DateTime, index=True)
    place = Column(String(50), index=True, nullable=True)
    info = Column(String(255), nullable=False)
    type = Column(String(25), index=True)
    source_kind = Column(String(25), nullable=False, default="custom", server_default="custom")
    source_id = Column(String(255), nullable=True)
    source_url = Column(String(1000), nullable=True)

    owner_id = Column(Integer, ForeignKey("users.id"))
    owner = relationship("Accounts", back_populates="calendar_objects")

    __table_args__ = (
        Index(
            "uq_calendar_owner_source",
            "owner_id",
            "source_kind",
            "source_id",
            unique=True,
        ),
    )


class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    email_enabled = Column(Boolean, nullable=False, default=False, server_default="0")
    discord_enabled = Column(Boolean, nullable=False, default=False, server_default="0")
    discord_webhook_encrypted = Column(Text, nullable=True)
    digest_time = Column(Time, nullable=False, default=time(7, 0))
    timezone = Column(String(64), nullable=False, default="America/New_York")
    email_verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    owner = relationship("Accounts", back_populates="notification_preference")


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    token_hash = Column(String(64), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, nullable=False)
    expires_at = Column(DateTime, nullable=False, index=True)
    consumed_at = Column(DateTime, nullable=True)

    owner = relationship("Accounts", back_populates="email_verification_tokens")


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    channel = Column(String(16), nullable=False)
    local_date = Column(Date, nullable=False)
    status = Column(String(16), nullable=False, default="pending")
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    next_attempt_at = Column(DateTime, nullable=True, index=True)
    sent_at = Column(DateTime, nullable=True)
    last_error = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=False)

    owner = relationship("Accounts", back_populates="notification_deliveries")

    __table_args__ = (
        Index(
            "uq_notification_delivery_day",
            "user_id",
            "channel",
            "local_date",
            unique=True,
        ),
    )
