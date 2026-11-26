from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from letters.models import Letter
from .models import Contract, Category, Tag

from contracts.templatetags.fristo_tags import deadline_badge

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


class DashboardTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="user_test_a",
                                               email="user_test_a@example.com",
                                               password="user_test_a_123")
        self.user_b = User.objects.create_user(username="user_test_b",
                                               email="user_test_b@example.com",
                                               password="user_test_b123")
        self.category = Category.objects.create(user=self.user_a, name="test_category")
        today = date.today()

        self.due_gym = Contract.objects.create(
            name="Due gym",
            user=self.user_a,
            category=self.category,
            start_date=today,
            first_term_months=1,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=30,
            is_active=True,
        )

        self.inactive_gym = Contract.objects.create(
            name="Inactive gym",
            user=self.user_a,
            category=self.category,
            start_date=today,
            first_term_months=1,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=30,
            is_active=False,
        )

        self.far_gym = Contract.objects.create(
            name="Far gym",
            user=self.user_a,
            category=self.category,
            start_date=today,
            first_term_months=6,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=30,
            is_active=True,
        )

        self.tax_letter = Letter.objects.create(
            user=self.user_a,
            title="Tax letter",
            sender="Finanzamt",
            received_on=today - timedelta(days=5),
            respond_by=today - timedelta(days=1),
            status=Letter.Status.OPEN,
        )

        self.answered_letter = Letter.objects.create(
            user=self.user_a,
            title="Answered letter",
            sender="Stadtwerke",
            received_on=today - timedelta(days=10),
            respond_by=today - timedelta(days=2),
            status=Letter.Status.ANSWERED,
        )

    def test_visitor_redirects_to_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            response, reverse("login") + "?next=" + reverse("dashboard")
        )

    def test_user_a_sees_due_items(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Due gym")
        self.assertContains(response, "Tax letter")

    def test_user_a_does_not_see_filtered_items(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "Inactive gym")
        self.assertNotContains(response, "Far gym")
        self.assertNotContains(response, "Answered letter")

    def test_user_b_sees_nothing_from_a(self):
        self.client.force_login(self.user_b)
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "Due gym")
        self.assertNotContains(response, "Tax letter")
        self.assertNotContains(response, "Inactive gym")
        self.assertNotContains(response, "Far gym")
        self.assertNotContains(response, "Answered letter")


class DeadlineBadgeTest(SimpleTestCase):
    def test_color(self):
        self.assertEqual(deadline_badge(None), "green")
        self.assertEqual(deadline_badge(0), "red")
        self.assertEqual(deadline_badge(7), "red")
        self.assertEqual(deadline_badge(8), "amber")
        self.assertEqual(deadline_badge(30), "amber")
        self.assertEqual(deadline_badge(31), "green")


class ContractSearchTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="user_test_a",
            email="user_test_a@example.com",
            password="user_test_a_123",
        )
        self.user_b = User.objects.create_user(
            username="user_test_b",
            email="user_test_b@example.com",
            password="user_test_b_123",
        )

        self.sport = Category.objects.create(user=self.user_a, name="Sport")
        self.home = Category.objects.create(user=self.user_a, name="Home")
        self.yearly = Tag.objects.create(user=self.user_a, name="Yearly")

        today = date.today()
        self.gym = Contract.objects.create(
            name="Gym",
            user=self.user_a,
            category=self.sport,
            start_date=today,
            first_term_months=1,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=Decimal("30"),
        )
        self.gym.tags.add(self.yearly)

        self.internet = Contract.objects.create(
            name="Internet",
            user=self.user_a,
            category=self.home,
            start_date=today,
            first_term_months=1,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=Decimal("40"),
            notes="fiber",
        )

        self.b_category = Category.objects.create(user=self.user_b, name="B category")
        self.b_contract = Contract.objects.create(
            name="B secret",
            user=self.user_b,
            category=self.b_category,
            start_date=today,
            first_term_months=1,
            renewal_term_months=None,
            notice_period_days=10,
            monthly_cost=Decimal("20"),
        )

        self.client.force_login(self.user_a)

    def test_search_by_name(self):
        response = self.client.get(reverse("contracts:contract-list") + "?q=gym")
        self.assertContains(response, "Gym")
        self.assertNotContains(response, "Internet")

    def test_search_in_notes(self):
        response = self.client.get(reverse("contracts:contract-list") + "?q=fiber")
        self.assertContains(response, "Internet")
        self.assertNotContains(response, "Gym")

    def test_filter_by_category(self):
        url = reverse("contracts:contract-list") + f"?category={self.sport.pk}"
        response = self.client.get(url)
        self.assertContains(response, "Gym")
        self.assertNotContains(response, "Internet")

    def test_filter_by_tag(self):
        url = reverse("contracts:contract-list") + f"?tag={self.yearly.pk}"
        response = self.client.get(url)
        self.assertContains(response, "Gym")
        self.assertNotContains(response, "Internet")

    def test_sort_by_name(self):
        response = self.client.get(reverse("contracts:contract-list") + "?sort=name")
        names = [c.name for c in response.context["contracts"]]
        self.assertEqual(names, ["Gym", "Internet"])

    def test_sort_by_cost(self):
        response = self.client.get(reverse("contracts:contract-list") + "?sort=cost")
        costs = [c.monthly_cost for c in response.context["contracts"]]
        self.assertEqual(costs, [Decimal("30"), Decimal("40")])

    def test_bad_values_do_not_crash(self):
        response = self.client.get(
            reverse("contracts:contract-list") + "?category=abc&sort=hack"
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Gym")
        self.assertContains(response, "Internet")

    def test_privacy_other_users_category(self):
        url = reverse("contracts:contract-list") + f"?category={self.b_category.pk}"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "B secret")
        self.assertContains(response, "Gym")
        self.assertContains(response, "Internet")

class ContractFilterPersistenceTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="pass123")
        self.cat_a = Category.objects.create(name="Legal", user=self.user)
        self.cat_b = Category.objects.create(name="Software", user=self.user)
        self.contract_a = Contract.objects.create(
            name="Legal Contract",
            category=self.cat_a,
            user=self.user,
            start_date=date.today(),
            first_term_months=12,
            notice_period_days = 30,
            monthly_cost = 10
        )
        self.contract_b = Contract.objects.create(
            name="Software Contract",
            category=self.cat_b,
            user=self.user,
            start_date=date.today(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=10
        )
        self.client.force_login(self.user)
        self.list_url = reverse("contracts:contract-list")

    def test_filters_are_remembered(self):
        self.client.get(self.list_url, {"category": self.cat_a.pk})
        response = self.client.get(self.list_url)
        contracts = response.context["contracts"]
        self.assertIn(self.contract_a, contracts)
        self.assertNotIn(self.contract_b, contracts)

    def test_reset_clears_filters(self):
        self.client.get(self.list_url, {"category": self.cat_a.pk})
        self.assertRedirects(
            self.client.get(self.list_url, {"reset": "1"}),
            self.list_url,
        )
        response = self.client.get(self.list_url)
        contracts = response.context["contracts"]
        self.assertIn(self.contract_a, contracts)
        self.assertIn(self.contract_b, contracts)