from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .models import Contract, Category

User = get_user_model()


class ContractRenewalTest(SimpleTestCase):
    def _make_contract(self, start, first, renewal, notice):
        return Contract(start_date=start,
                        first_term_months=first,
                        renewal_term_months=renewal,
                        notice_period_days=notice)

    def test_normal_case(self):
        c = self._make_contract(date(2026, 1, 1), 12, 12, 30)
        today = date(2026, 11, 20)
        self.assertEqual(c.term_end(today=today), date(2027, 1, 1))
        self.assertEqual(c.last_day_to_cancel(today=today), date(2026, 12, 2))
        self.assertEqual(c.days_left(today=today), 12)

    def test_start_on_31(self):
        c = self._make_contract(date(2026, 1, 31), 1, 1, 0)
        today = date(2026, 2, 10)
        self.assertEqual(c.term_end(today=today), date(2026, 2, 28))
        self.assertEqual(c.days_left(today=today), 18)

    def test_leap_year_feb(self):
        c = self._make_contract(date(2028, 1, 31), 1, 1, 0)
        today = date(2028, 2, 10)
        self.assertEqual(c.term_end(today=today), date(2028, 2, 29))
        self.assertEqual(c.days_left(today=today), 19)

    def test_deadline_passed(self):
        c = self._make_contract(date(2025, 12, 1), 12, 12, 30)
        today = date(2026, 11, 20)
        self.assertEqual(c.last_day_to_cancel(today=today), date(2027, 11, 1))
        self.assertEqual(c.days_left(today=today), 346)

    def test_no_renewal_expired(self):
        c = self._make_contract(date(2025, 1, 1), 6, None, 30)
        today = date(2026, 11, 20)
        self.assertIsNone(c.last_day_to_cancel(today=today))
        self.assertIsNone(c.days_left(today=today))

    def test_deadline_today(self):
        c = self._make_contract(date(2026, 1, 1), 12, 12, 30)
        today = date(2026, 12, 2)
        self.assertEqual(c.last_day_to_cancel(today=today), date(2026, 12, 2))
        self.assertEqual(c.days_left(today=today), 0)


class ContractPrivacyTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="user_test_a",
                                               email="user_test_a@example.com",
                                               password="user_test_a_123")
        self.user_b = User.objects.create_user(username="user_test_b",
                                               email="user_test_b@example.com",
                                               password="user_test_b123")
        self.category = Category.objects.create(user=self.user_a, name="test_category")
        self.contract = Contract.objects.create(user=self.user_a,
                                                category=self.category,
                                                name="test_contract",
                                                start_date=date(2026, 1, 1),
                                                first_term_months=12,
                                                notice_period_days=30,
                                                monthly_cost=Decimal("40"))

    def test_other_user_gets_404_on_contract(self):
        self.client.force_login(self.user_b)
        url = reverse("contracts:contract-detail", kwargs={"pk": self.contract.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_other_user_gets_404_on_category_update(self):
        self.client.force_login(self.user_b)
        url = reverse("contracts:category-update", kwargs={"pk": self.category.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_other_user_gets_404_on_category_delete(self):
        unprotected_category = Category.objects.create(user=self.user_a, name="Empty category")
        self.client.force_login(self.user_b)
        url = reverse("contracts:category-delete", kwargs={"pk": unprotected_category.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Category.objects.filter(pk=unprotected_category.pk).exists())

    def test_visitor_redirect_login(self):
        url = reverse("contracts:contract-list")
        response = self.client.get(url)
        expected_url = f"{reverse('login')}?next={url}"
        self.assertRedirects(response, expected_url)
