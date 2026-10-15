import base64
import hashlib
import html
import os
import secrets
import smtplib
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from email.message import EmailMessage
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import requests
from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException
from sqlalchemy import and_, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from sql.database import Local_session
from sql.models import (
    Accounts,
    Calendar_Object,
    EmailVerificationToken,
    NotificationDelivery,
    NotificationPreference,
)


DEFAULT_TIMEZONE = "America/New_York"
DEFAULT_DIGEST_TIME = time(7, 0)
RETRY_DELAYS = (timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=2))
MAX_ATTEMPTS = 4


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_or_create_preference(db: Session, user_id: int) -> NotificationPreference:
    preference = db.get(NotificationPreference, user_id)
    if preference is not None:
        return preference

    now = utc_now()
    preference = NotificationPreference(
        user_id=user_id,
        email_enabled=False,
        discord_enabled=False,
        digest_time=DEFAULT_DIGEST_TIME,
        timezone=DEFAULT_TIMEZONE,
        created_at=now,
        updated_at=now,
    )
    db.add(preference)
    try:
        db.commit()
        db.refresh(preference)
        return preference
    except IntegrityError:
        db.rollback()
        return db.get(NotificationPreference, user_id)


def preference_response(preference: NotificationPreference) -> dict:
    return {
        "email_enabled": bool(preference.email_enabled),
        "email_verified": preference.email_verified_at is not None,
        "discord_enabled": bool(preference.discord_enabled),
        "discord_configured": bool(preference.discord_webhook_encrypted),
        "digest_time": preference.digest_time.strftime("%H:%M"),
        "timezone": preference.timezone,
    }


def _fernet() -> Fernet:
    secret = os.environ.get("NOTIFICATION_ENCRYPTION_KEY", "")
    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Notification encryption is not configured",
        )
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_webhook(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_webhook(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode("ascii")).decode("utf-8")
    except InvalidToken as error:
        raise RuntimeError("Stored Discord webhook could not be decrypted") from error


def _smtp_settings() -> dict:
    required = {
        "host": os.environ.get("SMTP_HOST"),
        "from_address": os.environ.get("SMTP_FROM_EMAIL"),
    }
    if not all(required.values()):
        raise RuntimeError("Email delivery is not configured")
    try:
        port = int(os.environ.get("SMTP_PORT", "587"))
    except ValueError as error:
        raise RuntimeError("SMTP_PORT must be a number") from error
    return {
        **required,
        "port": port,
        "username": os.environ.get("SMTP_USERNAME"),
        "password": os.environ.get("SMTP_PASSWORD"),
        "starttls": os.environ.get("SMTP_STARTTLS", "true").lower() in {"1", "true", "yes"},
    }


def send_email(to_address: str, subject: str, text_body: str, html_body: str) -> None:
    settings = _smtp_settings()
    message = EmailMessage()
    message["From"] = settings["from_address"]
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings["host"], settings["port"], timeout=15) as smtp:
        if settings["starttls"]:
            smtp.starttls()
        if settings["username"]:
            smtp.login(settings["username"], settings["password"] or "")
        smtp.send_message(message)


def send_discord(webhook_url: str, content: str, embeds: list[dict]) -> None:
    batches = [embeds[index:index + 2] for index in range(0, len(embeds), 2)] or [[]]
    for index, batch in enumerate(batches):
        response = requests.post(
            webhook_url,
            json={"content": content if index == 0 else "Daily digest continued", "embeds": batch},
            timeout=15,
            allow_redirects=False,
        )
        if response.status_code not in {200, 204}:
            raise RuntimeError(f"Discord returned HTTP {response.status_code}")


def request_email_verification(
    db: Session,
    user: Accounts,
    email_sender=send_email,
    now: datetime | None = None,
) -> None:
    now = now or utc_now()
    latest = db.execute(
        select(EmailVerificationToken)
        .where(EmailVerificationToken.user_id == user.id)
        .order_by(EmailVerificationToken.created_at.desc())
    ).scalars().first()
    if latest and latest.created_at > now - timedelta(minutes=5):
        raise HTTPException(status_code=429, detail="Please wait five minutes before requesting another email")

    for old_token in db.execute(
        select(EmailVerificationToken).where(
            EmailVerificationToken.user_id == user.id,
            EmailVerificationToken.consumed_at.is_(None),
        )
    ).scalars():
        old_token.consumed_at = now

    raw_token = secrets.token_urlsafe(32)
    token = EmailVerificationToken(
        user_id=user.id,
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        created_at=now,
        expires_at=now + timedelta(hours=24),
    )
    db.add(token)

    public_url = os.environ.get("APP_PUBLIC_URL", "http://127.0.0.1:5500").rstrip("/")
    verify_url = f"{public_url}/profile.html?{urlencode({'verify_token': raw_token})}"
    text_body = f"Verify your Niner Atlas email address by opening this link within 24 hours:\n\n{verify_url}"
    html_body = (
        "<p>Verify your Niner Atlas email address by opening this link within 24 hours:</p>"
        f'<p><a href="{html.escape(verify_url, quote=True)}">Verify email address</a></p>'
    )
    try:
        email_sender(user.email, "Verify your Niner Atlas email", text_body, html_body)
        db.commit()
    except Exception:
        db.rollback()
        raise


def verify_email_token(db: Session, raw_token: str, now: datetime | None = None) -> None:
    now = now or utc_now()
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token = db.execute(
        select(EmailVerificationToken).where(EmailVerificationToken.token_hash == token_hash)
    ).scalar_one_or_none()
    if token is None or token.consumed_at is not None or token.expires_at < now:
        raise HTTPException(status_code=400, detail="This verification link is invalid or has expired")

    preference = get_or_create_preference(db, token.user_id)
    preference.email_verified_at = now
    preference.updated_at = now
    token.consumed_at = now
    db.commit()


def calendar_items_for_day(
    db: Session,
    user_id: int,
    local_day: date,
    timezone_name: str,
) -> list[Calendar_Object]:
    user_timezone = ZoneInfo(timezone_name)
    local_start = datetime.combine(local_day, time.min, tzinfo=user_timezone)
    local_end = local_start + timedelta(days=1)
    utc_start = local_start.astimezone(timezone.utc).replace(tzinfo=None)
    utc_end = local_end.astimezone(timezone.utc).replace(tzinfo=None)

    query = (
        select(Calendar_Object)
        .where(
            Calendar_Object.owner_id == user_id,
            Calendar_Object.start_time < utc_end,
            or_(
                Calendar_Object.end_time >= utc_start,
                and_(Calendar_Object.end_time.is_(None), Calendar_Object.start_time >= utc_start),
            ),
        )
        .order_by(Calendar_Object.start_time, Calendar_Object.name)
    )
    return list(db.execute(query).scalars())


def _event_group(item: Calendar_Object) -> str:
    if item.source_kind == "canvas" or item.type.lower() == "assignment":
        return "Assignments"
    if item.source_kind == "campus":
        return "Campus Events"
    return "Custom & Course Items"


def _local_time_text(item: Calendar_Object, timezone_name: str) -> str:
    user_timezone = ZoneInfo(timezone_name)
    start = item.start_time.replace(tzinfo=timezone.utc).astimezone(user_timezone)
    end = item.end_time.replace(tzinfo=timezone.utc).astimezone(user_timezone) if item.end_time else None
    start_text = start.strftime("%I:%M %p").lstrip("0")
    if end and end != start:
        end_text = end.strftime("%I:%M %p").lstrip("0")
        return f"{start_text}–{end_text}"
    prefix = "Due " if _event_group(item) == "Assignments" else ""
    return f"{prefix}{start_text}"


def build_digest(
    user: Accounts,
    items: list[Calendar_Object],
    local_day: date,
    timezone_name: str,
    is_test: bool = False,
) -> tuple[str, str, str, str, list[dict]]:
    day_label = local_day.strftime("%A, %B %d, %Y").replace(" 0", " ")
    prefix = "[TEST] " if is_test else ""
    subject = f"{prefix}Niner Atlas — {day_label}"

    if not items:
        heading = f"{prefix}You're all clear for {day_label}."
        text_body = f"{heading}\n\nThere are no calendar items scheduled for today."
        html_body = f"<h1>{html.escape(heading)}</h1><p>There are no calendar items scheduled for today.</p>"
        return subject, text_body, html_body, heading, []

    grouped: dict[str, list[Calendar_Object]] = defaultdict(list)
    for item in items:
        grouped[_event_group(item)].append(item)

    order = ("Assignments", "Campus Events", "Custom & Course Items")
    text_parts = [f"{prefix}{len(items)} item{'s' if len(items) != 1 else ''} for {day_label}"]
    html_parts = [f"<h1>{html.escape(text_parts[0])}</h1>"]
    embeds = []
    for group_name in order:
        group_items = grouped.get(group_name, [])
        if not group_items:
            continue
        text_parts.append(f"\n{group_name}")
        html_parts.append(f"<h2>{html.escape(group_name)}</h2><ul>")
        fields = []
        for item in group_items:
            time_text = _local_time_text(item, timezone_name)
            location = f" · {item.place}" if item.place else ""
            description = (item.info or "").strip()
            if len(description) > 240:
                description = description[:237] + "..."
            link = f"\n{item.source_url}" if item.source_url else ""
            text_parts.append(f"- {time_text} — {item.name}{location}\n  {description}{link}".rstrip())
            link_html = (
                f' <a href="{html.escape(item.source_url, quote=True)}">View source</a>'
                if item.source_url else ""
            )
            html_parts.append(
                f"<li><strong>{html.escape(time_text)} — {html.escape(item.name)}</strong>"
                f"{html.escape(location)}<br>{html.escape(description)}{link_html}</li>"
            )
            fields.append({
                "name": f"{time_text} — {item.name}"[:256],
                "value": f"{item.place or 'No location'}\n{description or 'No description'}"[:1024],
                "inline": False,
            })
        html_parts.append("</ul>")
        for index in range(0, len(fields), 10):
            title = group_name if index == 0 else f"{group_name} (continued)"
            embeds.append({"title": title, "fields": fields[index:index + 10], "color": 0x005035})

    discord_content = text_parts[0]
    return subject, "\n".join(text_parts), "".join(html_parts), discord_content, embeds


def _delivery_for_channel(
    db: Session,
    user_id: int,
    channel: str,
    local_day: date,
    now: datetime,
) -> NotificationDelivery | None:
    delivery = db.execute(
        select(NotificationDelivery).where(
            NotificationDelivery.user_id == user_id,
            NotificationDelivery.channel == channel,
            NotificationDelivery.local_date == local_day,
        )
    ).scalar_one_or_none()
    if delivery is not None:
        return delivery

    delivery = NotificationDelivery(
        user_id=user_id,
        channel=channel,
        local_date=local_day,
        status="pending",
        attempts=0,
        next_attempt_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(delivery)
    try:
        db.commit()
        db.refresh(delivery)
        return delivery
    except IntegrityError:
        db.rollback()
        return db.execute(
            select(NotificationDelivery).where(
                NotificationDelivery.user_id == user_id,
                NotificationDelivery.channel == channel,
                NotificationDelivery.local_date == local_day,
            )
        ).scalar_one_or_none()


def _record_failure(delivery: NotificationDelivery, error: Exception, now: datetime) -> None:
    delivery.attempts += 1
    delivery.updated_at = now
    delivery.last_error = f"{type(error).__name__}: delivery failed"[:255]
    if delivery.attempts >= MAX_ATTEMPTS:
        delivery.status = "failed"
        delivery.next_attempt_at = None
    else:
        delivery.status = "retrying"
        delivery.next_attempt_at = now + RETRY_DELAYS[delivery.attempts - 1]


def process_due_notifications(
    now: datetime | None = None,
    session_factory=Local_session,
    email_sender=send_email,
    discord_sender=send_discord,
) -> int:
    now = now or utc_now()
    delivered = 0
    with session_factory() as db:
        preferences = list(db.execute(
            select(NotificationPreference).where(
                or_(NotificationPreference.email_enabled, NotificationPreference.discord_enabled)
            )
        ).scalars())

        for preference in preferences:
            user = db.get(Accounts, preference.user_id)
            if user is None:
                continue
            user_timezone = ZoneInfo(preference.timezone)
            local_now = now.replace(tzinfo=timezone.utc).astimezone(user_timezone)
            if local_now.time().replace(tzinfo=None) < preference.digest_time:
                continue

            local_day = local_now.date()
            items = calendar_items_for_day(db, user.id, local_day, preference.timezone)
            subject, text_body, html_body, discord_content, embeds = build_digest(
                user, items, local_day, preference.timezone
            )

            channels = []
            if preference.email_enabled and preference.email_verified_at:
                channels.append("email")
            if preference.discord_enabled and preference.discord_webhook_encrypted:
                channels.append("discord")

            for channel in channels:
                delivery = _delivery_for_channel(db, user.id, channel, local_day, now)
                if delivery is None or delivery.status in {"sent", "failed"}:
                    continue
                if delivery.next_attempt_at and delivery.next_attempt_at > now:
                    continue
                try:
                    if channel == "email":
                        email_sender(user.email, subject, text_body, html_body)
                    else:
                        discord_sender(
                            decrypt_webhook(preference.discord_webhook_encrypted),
                            discord_content,
                            embeds,
                        )
                    delivery.attempts += 1
                    delivery.status = "sent"
                    delivery.sent_at = now
                    delivery.next_attempt_at = None
                    delivery.last_error = None
                    delivery.updated_at = now
                    delivered += 1
                except Exception as error:
                    _record_failure(delivery, error, now)
                db.commit()
    return delivered


def send_test_notification(
    db: Session,
    user: Accounts,
    preference: NotificationPreference,
    channel: str,
    email_sender=send_email,
    discord_sender=send_discord,
) -> None:
    local_day = datetime.now(ZoneInfo(preference.timezone)).date()
    items = calendar_items_for_day(db, user.id, local_day, preference.timezone)
    subject, text_body, html_body, discord_content, embeds = build_digest(
        user, items, local_day, preference.timezone, is_test=True
    )
    if channel == "email":
        if preference.email_verified_at is None:
            raise HTTPException(status_code=409, detail="Verify your email before sending a test")
        email_sender(user.email, subject, text_body, html_body)
        return
    if channel == "discord":
        if not preference.discord_webhook_encrypted:
            raise HTTPException(status_code=409, detail="Add a Discord webhook before sending a test")
        discord_sender(decrypt_webhook(preference.discord_webhook_encrypted), discord_content, embeds)
        return
    raise HTTPException(status_code=404, detail="Unknown notification channel")
