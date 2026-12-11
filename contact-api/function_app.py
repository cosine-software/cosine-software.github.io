import logging
import os
import re
import smtplib
import ssl
from datetime import datetime, timezone
from email.message import EmailMessage
from html import escape

import azure.functions as func
from azure.core import MatchConditions
from azure.core.exceptions import ResourceExistsError, ResourceModifiedError
from azure.data.tables import TableServiceClient

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

ALLOWED_ORIGIN = "https://cosine-software.github.io"
EMAIL_PATTERN = re.compile(r"^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$")
MAX_REQUEST_BYTES = 131072
MAX_DAILY_MESSAGES = 30


def respond(req, status, message):
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if "application/json" in req.headers.get("Accept", ""):
        import json
        return func.HttpResponse(
            json.dumps({"ok": status == 200, "message": message}),
            status_code=status,
            mimetype="application/json",
            headers=headers,
        )
    body = (
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
        "<title>Cosine Software contact</title></head><body>"
        f"<p>{escape(message)}</p>"
        f"<p><a href=\"{ALLOWED_ORIGIN}/#contact\">Return to Cosine Software</a></p>"
        "</body></html>"
    )
    return func.HttpResponse(body, status_code=status, mimetype="text/html", headers=headers)


def reserve_message():
    service = TableServiceClient.from_connection_string(os.environ["AzureWebJobsStorage"])
    table = service.create_table_if_not_exists("ContactDailyLimit")
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for _ in range(10):
        try:
            table.create_entity({"PartitionKey": "daily", "RowKey": day, "count": 1})
            return True
        except ResourceExistsError:
            entity = table.get_entity("daily", day)
            if entity["count"] >= MAX_DAILY_MESSAGES:
                return False
            entity["count"] += 1
            try:
                table.update_entity(
                    entity, etag=entity.metadata["etag"],
                    match_condition=MatchConditions.IfNotModified,
                )
                return True
            except ResourceModifiedError:
                continue
    raise RuntimeError("Unable to reserve a contact submission")


def deliver(email, message):
    user = os.environ["SMTP_USER"]
    password = os.environ["SMTP_PASS"]
    recipient = os.environ["CONTACT_RECIPIENT"]
    mail = EmailMessage()
    mail["From"] = user
    mail["To"] = recipient
    mail["Reply-To"] = email
    mail["Subject"] = "New Cosine Software enquiry"
    mail.set_content(f"From: {email}\n\n{message}\n")
    with smtplib.SMTP_SSL(
        os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        int(os.environ.get("SMTP_PORT", "465")),
        context=ssl.create_default_context(), timeout=20,
    ) as server:
        server.login(user, password)
        server.send_message(mail)


@app.route(route="contact", methods=["POST"])
def contact(req: func.HttpRequest) -> func.HttpResponse:
    if req.headers.get("Origin") not in (None, ALLOWED_ORIGIN):
        return respond(req, 403, "This request is not allowed.")
    if len(req.get_body()) > MAX_REQUEST_BYTES:
        return respond(req, 413, "Your message is too long.")

    fields = req.form
    email = fields.get("_replyto", "").strip()
    message = fields.get("message", "").strip()
    if fields.get("website", "").strip():
        return respond(req, 200, "Thank you. Your message has been sent.")
    if (
        len(email) > 254 or not EMAIL_PATTERN.fullmatch(email)
        or "\r" in email or "\n" in email
        or not message or len(message) > 10000
    ):
        return respond(req, 400, "Please enter a valid email address and message.")

    try:
        if not reserve_message():
            return respond(req, 429, "The contact form is temporarily unavailable. Please try again tomorrow.")
        deliver(email, message)
    except Exception as error:
        logging.error("Contact delivery failed: %s", type(error).__name__)
        return respond(req, 503, "We couldn't confirm delivery. Please try again later.")
    return respond(req, 200, "Thank you. Your message has been sent.")
