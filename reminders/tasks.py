from datetime import date
from django.core.mail import send_mail
from celery import shared_task
from .models import ReminderLog

from contracts.models import Contract


@shared_task
def add(x, y):
    return x + y


@shared_task
def send_deadline_reminders(today=None):
    if today is None:
        today = date.today()

    contracts = Contract.objects.filter(is_active=True).select_related("user")

    sent = 0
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

        send_mail(
            subject=f"Deadline reminder: {contract.name}",
            message=f"Your contract '{contract.name}' has {days} day(s) left.",
            from_email=None,
            recipient_list=[contract.user.email],
        )
        ReminderLog.objects.create(
            kind=ReminderLog.Kind.CONTRACT,
            object_id=contract.pk,
            deadline=deadline,
            days_before=days,
            user=contract.user,
        )
        sent += 1
    return sent
