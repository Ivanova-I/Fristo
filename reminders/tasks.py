import logging
from datetime import date
from smtplib import SMTPException

from celery import shared_task
from django.core.mail import send_mail
from django.utils import timezone

from contracts.models import Contract
from .models import ReminderLog

logger = logging.getLogger(__name__)

MAIL_ERRORS = (SMTPException, OSError)


@shared_task(bind=True, max_retries=5)
def send_deadline_reminders(self, today=None):
    if today is None:
        today = timezone.localdate()
    elif isinstance(today, str):
        today = date.fromisoformat(today)

    contracts = Contract.objects.filter(is_active=True).select_related("user")

    sent = 0
    failed = 0
    for contract in contracts:
        days = contract.days_left(today=today)
        if days is None:
            continue
        if days != contract.user.reminder_days_before:
            continue

        deadline = contract.last_day_to_cancel(today=today)
        if ReminderLog.objects.filter(
                kind=ReminderLog.Kind.CONTRACT,
                object_id=contract.pk,
                deadline=deadline,
                days_before=days,
        ).exists():
            continue

        try:
            send_mail(
                subject=f"Deadline reminder: {contract.name}",
                message=f"Your contract '{contract.name}' has {days} day(s) left.",
                from_email=None,
                recipient_list=[contract.user.email],
            )
        except MAIL_ERRORS:
            logger.warning("Reminder for contract %s failed, will retry.", contract.pk)
            failed += 1
            continue

        ReminderLog.objects.create(
            kind=ReminderLog.Kind.CONTRACT,
            object_id=contract.pk,
            deadline=deadline,
            days_before=days,
            user=contract.user,
        )
        sent += 1

    if failed:
        raise self.retry(
            kwargs={"today": today.isoformat()},
            countdown=60 * 2 ** self.request.retries,
        )
    return sent