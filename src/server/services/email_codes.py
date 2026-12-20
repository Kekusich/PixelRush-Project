import asyncio
import hashlib
import json
import logging
import secrets
import smtplib
import ssl
import urllib.error
import urllib.request
from email.message import EmailMessage
from typing import Literal

from server.core.redis import get_redis
from server.exceptions.auth import CodeLimitError, InvalidCodeError, MailError
from server.settings import settings

Purpose = Literal["register", "reset"]
TTL = 600
ATTEMPTS = 5
logger = logging.getLogger(__name__)


def _send_brevo(email: str, subject: str, text: str) -> None:
    request = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(
            {
                "sender": {"name": settings.MAIL_FROM_NAME, "email": settings.MAIL_FROM},
                "to": [{"email": email}],
                "subject": subject,
                "textContent": text,
            }
        ).encode(),
        headers={"api-key": settings.BREVO_API_KEY, "Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=8):
        pass


def send_email(email: str, purpose: Purpose, code: str) -> None:
    if settings.BREVO_API_KEY:
        action = "Подтверждение почты" if purpose == "register" else "Сброс пароля"
        _send_brevo(
            email,
            f"PixelRush — {action}",
            f"{action} в PixelRush. Ваш код: {code}\n"
            "Код действует 10 минут. Никому его не сообщайте.\n"
            "Если вы не запрашивали код, проигнорируйте письмо.",
        )
        return
    message = EmailMessage()
    action = "Подтверждение почты" if purpose == "register" else "Сброс пароля"
    message["Subject"] = f"PixelRush — {action}"
    message["From"] = settings.SMTP_FROM
    message["To"] = email
    message.set_content(
        f"{action} в PixelRush. Ваш код: {code}\n"
        "Код действует 10 минут. Никому его не сообщайте.\n"
        "Если вы не запрашивали код, проигнорируйте письмо."
    )
    context = ssl.create_default_context()
    if settings.SMTP_SSL:
        client = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8, context=context)
    else:
        client = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8)
    with client:
        if not settings.SMTP_SSL:
            client.starttls(context=context)
        if settings.SMTP_USERNAME:
            client.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        client.send_message(message)


def _key(email: str, purpose: Purpose) -> str:
    return f"email-code:{purpose}:" + hashlib.sha256(email.encode()).hexdigest()


def _digest(key: str, code: str) -> str:
    return hashlib.sha256(f"{key}:{code}".encode()).hexdigest()


async def reserve(email: str, purpose: Purpose) -> None:
    if not settings.BREVO_API_KEY and (not settings.SMTP_HOST or not settings.SMTP_FROM):
        raise MailError
    if not await get_redis().set(_key(email, purpose) + ":cooldown", "1", nx=True, ex=60):
        raise CodeLimitError


async def deliver(email: str, purpose: Purpose) -> None:
    key = _key(email, purpose)
    code = f"{secrets.randbelow(1000000):06d}"
    try:
        await asyncio.to_thread(send_email, email, purpose, code)
    except (OSError, ValueError, smtplib.SMTPException, urllib.error.URLError) as exc:
        logger.warning("Email delivery failed (%s): %s", type(exc).__name__, exc)
        if purpose == "register":
            raise MailError from exc
        return
    async with get_redis().pipeline() as pipe:
        pipe.hset(key, mapping={"digest": _digest(key, code), "attempts": ATTEMPTS})
        pipe.expire(key, TTL)
        await pipe.execute()


# Check, count attempts and consume in one operation even for concurrent requests.
_CONSUME = """
local digest = redis.call('HGET', KEYS[1], 'digest')
if not digest then return 0 end
if digest == ARGV[1] then
    redis.call('DEL', KEYS[1])
    return 1
end
if redis.call('HINCRBY', KEYS[1], 'attempts', -1) <= 0 then
    redis.call('DEL', KEYS[1])
end
return 0
"""


async def consume(email: str, purpose: Purpose, code: str) -> None:
    key = _key(email, purpose)
    if not await get_redis().eval(_CONSUME, 1, key, _digest(key, code)):
        raise InvalidCodeError
