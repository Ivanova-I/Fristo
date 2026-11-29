from django.test import TestCase
from datetime import date, timedelta
from django.core import mail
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
