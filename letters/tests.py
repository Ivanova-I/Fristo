from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Letter

User = get_user_model()


class LetterPrivacyTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="user_test_a",
            email="user_test_a@example.com",
            password="user_test_a_123",
        )
        self.user_b = User.objects.create_user(
            username="user_test_b",
            email="user_test_b@example.com",
            password="user_test_b123",
        )
        self.letter = Letter.objects.create(
            user=self.user_a,
            title="Important letter",
            sender="Finanzamt",
            received_on=date(2026, 1, 1),
        )
        self.client.force_login(self.user_b)

    def test_detail_404(self):
        url = reverse("letters:letter-detail", kwargs={"pk": self.letter.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_update_and_delete_404(self):
        update_url = reverse("letters:letter-update", kwargs={"pk": self.letter.pk})
        delete_url = reverse("letters:letter-delete", kwargs={"pk": self.letter.pk})
        self.assertEqual(self.client.get(update_url).status_code, 404)
        self.assertEqual(self.client.get(delete_url).status_code, 404)

    def test_list_does_not_show_other_users_letter(self):
        response = self.client.get(reverse("letters:letter-list"))
        self.assertNotContains(response, self.letter.title)

    def test_delete_post_does_not_delete(self):
        url = reverse("letters:letter-delete", kwargs={"pk": self.letter.pk})
        self.client.post(url)
        self.assertTrue(Letter.objects.filter(pk=self.letter.pk).exists())