from datetime import date, timedelta
from smtplib import SMTPException
from unittest.mock import patch

from celery.exceptions import Retry
from django.core import mail
from django.test import TestCase

from accounts.models import AppUser
from contracts.models import Contract, Category
from .models import ReminderLog
from .tasks import send_deadline_reminders


class SendDeadlineRemindersTests(TestCase):
    def setUp(self):
        self.user = AppUser.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="testpass123",
            reminder_days_before=14,
        )
        self.category = Category.objects.create(
            user=self.user,
            name="Test Category")
        self.contract = Contract.objects.create(
            user=self.user,
            category=self.category,
            name="Test Contract",
            start_date=date.today() - timedelta(days=321),
            first_term_months=12,
            notice_period_days=30,
            is_active=True,
            monthly_cost=20
        )
        self.fake_today = self.contract.last_day_to_cancel() - timedelta(days=14)

    def test_reminder_is_sent_once(self):
        result = send_deadline_reminders(today=self.fake_today)
        self.assertEqual(result, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

        result = send_deadline_reminders(today=self.fake_today)
        self.assertEqual(result, 0)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(ReminderLog.objects.count(), 1)

    def test_no_reminder_on_other_day(self):
        result = send_deadline_reminders(today=self.fake_today - timedelta(days=1))
        self.assertEqual(result, 0)
        self.assertEqual(len(mail.outbox), 0)

    @patch("reminders.tasks.send_mail", side_effect=SMTPException("server down"))
    def test_failed_send_asks_for_retry_and_writes_no_log(self, mock_send):
        with self.assertRaises(Retry):
            send_deadline_reminders(today=self.fake_today)
        self.assertEqual(ReminderLog.objects.count(), 0)

    def test_retry_after_failure_sends_exactly_once(self):
        with patch("reminders.tasks.send_mail", side_effect=SMTPException("server down")):
            with self.assertRaises(Retry):
                send_deadline_reminders(today=self.fake_today)
        result = send_deadline_reminders(today=self.fake_today.isoformat())
        self.assertEqual(result, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(ReminderLog.objects.count(), 1)

    def test_one_failed_mail_does_not_stop_the_others(self):
        Contract.objects.create(
            user=self.user,
            category=self.category,
            name="Second Contract",
            start_date=self.contract.start_date,
            first_term_months=12,
            notice_period_days=30,
            is_active=True,
            monthly_cost=10,
        )

        def fail_for_first_contract(*args, **kwargs):
            if "Test Contract" in kwargs["subject"]:
                raise SMTPException("rejected")
            return 1

        with patch("reminders.tasks.send_mail", side_effect=fail_for_first_contract):
            with self.assertRaises(Retry):
                send_deadline_reminders(today=self.fake_today)
        self.assertEqual(ReminderLog.objects.count(), 1)