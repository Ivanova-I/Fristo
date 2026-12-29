import time
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core import mail

from .forms import UserRegisterForm
from .models import AppUser
from .tasks import send_welcome_email
from smtplib import SMTPException

User = get_user_model()


class DuplicateEmail(TestCase):
    def setUp(self):
        User.objects.create_user(
            username="anna",
            email="anna@example.com",
            password="aNna!23@")

    def test_duplicate_email_rejected_case_insensitive(self):
        form = UserRegisterForm(
            data={
                "username": "anna1",
                "email": "ANNA@Example.com",
                "password1": "aNna!23@",
                "password2": "aNna!23@",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)


class GroupPermissionsTests(TestCase):
    def test_support_group_permission(self):
        support_group = Group.objects.get(name="Support")
        codenames = set(support_group.permissions.values_list("codename", flat=True))
        self.assertEqual(codenames, {"view_appuser", "change_appuser"})

    def test_editors_group_permission(self):
        editors_group = Group.objects.get(name="Editors")
        codenames = set(editors_group.permissions.values_list("codename", flat=True))
        self.assertEqual(codenames, {"view_provider", "add_provider", "change_provider", "delete_provider"})


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser",
                                             password="test123",
                                             email="testuser@example.de")
        self.private_url = reverse("contracts:category-list")
        self.login_url = reverse("login")

    def test_login_redirect_to_next(self):
        url = f"{self.login_url}?next={self.private_url}"
        response = self.client.post(url, {"username": "testuser", "password": "test123"})
        self.assertRedirects(response, self.private_url)

    def test_wrong_password(self):
        response = self.client.post(self.login_url, {"username": "testuser", "password": "nnn"})
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_reset_email_sent(self):
        response = self.client.post(reverse("password_reset"), {"email": "testuser@example.de"})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)


@override_settings(IDLE_TIMEOUT=300)
class IdleLogoutTests(TestCase):
    def setUp(self):
        self.user = AppUser.objects.create_user(username="testuser",
                                                password="test123",
                                                email="testuser@example.de")
        self.client.force_login(self.user)

    def set_last_activity(self, value):
        session = self.client.session
        session["last_activity"] = value
        session.save()

    def test_idle_logout(self):
        self.set_last_activity(time.time() - settings.IDLE_TIMEOUT - 10)

        response = self.client.get(reverse("contracts:category-list"))
        self.assertRedirects(response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_active_user_logged_in(self):
        self.set_last_activity(time.time())
        response = self.client.get(reverse("contracts:category-list"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("_auth_user_id", self.client.session)


class SendWelcomeEmailTests(TestCase):
    def setUp(self):
        self.user = AppUser.objects.create_user(
            username="newuser",
            email="new@example.com",
            password="testpass123",
        )

    def test_welcome_email_sent(self):
        send_welcome_email(self.user.pk)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    @patch("accounts.views.send_welcome_email.delay")
    def test_register_view_calls_delay(self, mock_delay):
        self.client.post(reverse("register"), {
            "username": "registered_user",
            "email": "registered@example.com",
            "password1": "Str0ngPass!2026",
            "password2": "Str0ngPass!2026",
        })
        new_user = AppUser.objects.get(email="registered@example.com")
        mock_delay.assert_called_once_with(new_user.pk)

    @patch("accounts.tasks.send_mail", side_effect=SMTPException("server down"))
    def test_welcome_email_failure_is_raised_for_retry(self, mock_send):
        with self.assertRaises(SMTPException):
            send_welcome_email(self.user.pk)

    def test_welcome_email_for_deleted_user_does_nothing(self):
        send_welcome_email(999999)
        self.assertEqual(len(mail.outbox), 0)
