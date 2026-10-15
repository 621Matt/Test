from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime, time
from typing import Literal, Optional
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import re

# Validates the recieved data matches the format in models.py
class AccountValidation(BaseModel):
    username : str
    email : str
    password : str
    
class LoginRequest(BaseModel):
    username: str
    password: str

class CalendarObjectValidation(BaseModel):
    name: str
    start_time: datetime
    end_time: datetime
    place: Optional[str] = None
    info: str
    type: str
    source_kind: Optional[Literal["custom", "campus", "canvas"]] = None
    source_id: Optional[str] = Field(default=None, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("source_url")
    @classmethod
    def validate_source_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("source_url must be an HTTP or HTTPS URL")
        return value

    @model_validator(mode="after")
    def validate_dates_and_source(self):
        if (self.start_time.tzinfo is None) != (self.end_time.tzinfo is None):
            raise ValueError("start_time and end_time must use the same timezone format")
        if self.end_time < self.start_time:
            raise ValueError("end_time must be at or after start_time")
        if self.source_kind in {"campus", "canvas"} and not self.source_id:
            raise ValueError("source_id is required for imported events")
        return self


class NotificationPreferenceUpdate(BaseModel):
    email_enabled: bool
    discord_enabled: bool
    digest_time: time
    timezone: str = Field(min_length=1, max_length=64)
    discord_webhook_url: Optional[str] = Field(default=None, max_length=1000)
    clear_discord_webhook: bool = False

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as error:
            raise ValueError("Unknown IANA timezone") from error
        return value

    @field_validator("discord_webhook_url")
    @classmethod
    def validate_discord_webhook(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        parsed = urlparse(value)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "discord.com"
            or parsed.port is not None
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or not re.fullmatch(r"/api/webhooks/\d+/[A-Za-z0-9._-]+", parsed.path)
        ):
            raise ValueError("Enter a valid Discord webhook URL")
        return value


class EmailVerificationRequest(BaseModel):
    token: str = Field(min_length=32, max_length=256)
