import logging
import smtplib
from email.message import EmailMessage

from celery import Celery
from celery.exceptions import CeleryError
from kombu.exceptions import OperationalError

from src.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)
celery_app = Celery("tasks", broker=settings.redis_url)
celery_app.conf.update(
    task_ignore_result=True,
    broker_connection_retry_on_startup=True,
    task_serializer="json",
    accept_content=["json"],
    task_publish_retry=False,
)


@celery_app.task(
    autoretry_for=(OSError, smtplib.SMTPException),
    retry_backoff=True,
    max_retries=3,
)
def send_task_email(email: str, title: str) -> None:
    message = EmailMessage()
    message["From"] = settings.smtp_sender
    message["To"] = email
    message["Subject"] = "New task created"
    message.set_content(f"Your new task: {title}")
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.send_message(message)


def enqueue_notification(email: str, title: str) -> None:
    try:
        send_task_email.delay(email, title)
    except (CeleryError, OperationalError, OSError):
        logger.exception("Could not enqueue task notification")
