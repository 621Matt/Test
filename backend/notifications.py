
import os
import logging
from pathlib import Path
from html import escape

from dotenv import load_dotenv
from fastapi_mail import (
    FastMail,
    MessageSchema,
    ConnectionConfig,
    MessageType
)

# Load the backend .env file.
ENV_PATH = Path(__file__).resolve().parent / ".env"

load_dotenv(ENV_PATH)

logger = logging.getLogger(__name__)

required_vars = [
    "MAIL_USERNAME",
    "MAIL_PASSWORD",
    "MAIL_FROM"
]

missing_vars = [
    var for var in required_vars
    if not os.getenv(var)
]

if missing_vars:
    raise RuntimeError(
        f"Missing email environment variables: {missing_vars}. "
        f"Check your .env file at {ENV_PATH}"
    )


# Mailtrap SMTP configuration.
conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD"),
    MAIL_FROM=os.getenv("MAIL_FROM"),
    MAIL_FROM_NAME="Niner Atlas",
    MAIL_PORT=587,
    MAIL_SERVER="smtp.gmail.com",
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)


async def sendEmail(user, events):

    event_html = ""

    # Generate HTML for every upcoming event.
    for event in events:

        start_time = event.start_time.strftime(
            "%B %d, %Y at %I:%M %p"
        )

        end_time = (
            event.end_time.strftime("%I:%M %p")
            if event.end_time else "Not specified"
        )

        event_html += f"""
            <div style="
                padding: 15px;
                margin-bottom: 15px;
                border: 1px solid #ddd;
                border-radius: 8px;
            ">

                <h3>{escape(event.name or "Untitled Event")}</h3>

                <p><strong>Date:</strong> {escape(start_time)}</p>

                <p><strong>End Time:</strong> {escape(end_time)}</p>

                <p><strong>Location:</strong>
                    {escape(event.place or "Not specified")}
                </p>

                <p><strong>Type:</strong>
                    {escape(event.type or "Not specified")}
                </p>

                <p><strong>Description:</strong>
                    {escape(event.info or "No description")}
                </p>

            </div>
        """

    if not events:
        event_html = """
            <p>You currently have no upcoming calendar events.</p>
        """

    # Personalized email template.
    template = f"""
        <html>
        <body style="font-family: Arial, sans-serif;">

            <h2>Hello, {escape(user.username)}!</h2>

            <p>Here are your upcoming events from Niner Atlas.</p>

            <hr>

            <h3>Your Upcoming Calendar Events</h3>

            {event_html}

            <hr>

            <p>Thank you for using Niner Atlas!</p>

        </body>
        </html>
    """

    message = MessageSchema(
        subject="Your Upcoming Niner Atlas Events",
        recipients=[user.email],
        body=template,
        subtype=MessageType.html
    )

    fm = FastMail(conf)

    try:
        await fm.send_message(message)

        logger.info(
            "Test email sent for user %s",
            user.username
        )

    except Exception:
        logger.exception("Failed to send Niner Atlas email")
        raise

