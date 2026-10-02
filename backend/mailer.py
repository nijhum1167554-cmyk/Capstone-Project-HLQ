"""
Low-level email sending.

Sends emails using Flask-Mail and records every email attempt
in the EmailLog table.
"""

import html
import re

from flask import current_app, render_template
from flask_mail import Mail, Message
from sqlalchemy import create_engine, text

from config import DATABASE_URI

mail = Mail()


def html_to_text(markup):
    markup = re.sub(r"(?is)<(style|script|title).*?</\1>", "", markup)
    markup = re.sub(
        r"(?i)<br\s*/?>|</(p|h1|h2|tr|li|div)>",
        "\n",
        markup
    )

    text_content = html.unescape(
        re.sub(r"<[^>]+>", "", markup)
    )

    lines = (line.strip() for line in text_content.splitlines())

    return re.sub(
        r"\n{3,}",
        "\n\n",
        "\n".join(lines)
    ).strip()


def render_email(template, subject, **context):
    return render_template(
        f"emails/{template}.html",
        subject=subject,
        base_url=current_app.config.get(
            "APP_BASE_URL",
            "http://127.0.0.1:5000"
        ),
        **context
    )


def send_email(
    *,
    to,
    subject,
    template,
    email_type,
    application_id=None,
    sent_by=None,
    attachments=(),
    **context
):
    """
    Send one email and record the result in EmailLog.
    """

    config = current_app.config

    body_html = render_email(
        template,
        subject,
        **context
    )

    body_text = html_to_text(body_html)

    status = "Logged"
    error = None

    # If SMTP is configured, actually send the email
    if config.get("MAIL_SERVER"):

        try:
            message = Message(
                subject=subject,
                recipients=[to],
                html=body_html,
                body=body_text
            )

            for filename, content_type, data in attachments:
                message.attach(
                    filename,
                    content_type,
                    data
                )

            mail.send(message)

            status = "Sent"

        except Exception as e:

            status = "Failed"
            error = str(e)

            current_app.logger.warning(
                "Email to %s failed: %s",
                to,
                e
            )

    else:

        current_app.logger.info(
            "MAIL_SERVER not configured. "
            "Email logged but not sent: %s -> %s",
            subject,
            to
        )

    # Record email in SQL Server
    record = {
        "ApplicationID": application_id,
        "Recipient": to,
        "Subject": subject,
        "Body": body_text,
        "EmailType": email_type,
        "Status": status,
        "Error": error,
        "SentByUserID": sent_by
    }

    engine = create_engine(DATABASE_URI)

    with engine.begin() as connection:

        connection.execute(
            text(
                """
                INSERT INTO EmailLog
                (
                    ApplicationID,
                    Recipient,
                    Subject,
                    Body,
                    EmailType,
                    Status,
                    Error,
                    SentByUserID
                )
                VALUES
                (
                    :ApplicationID,
                    :Recipient,
                    :Subject,
                    :Body,
                    :EmailType,
                    :Status,
                    :Error,
                    :SentByUserID
                )
                """
            ),
            record
        )

    return record

if __name__ == "__main__":
    from app import app

    with app.app_context():
        result = send_email(
            to="test@example.com",
            subject="HLQ Test Email",
            template="test_email",
            email_type="Test"
        )

        print("Email result:")
        print(result)