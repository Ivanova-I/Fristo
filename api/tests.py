from datetime import date, timedelta
from decimal import Decimal
from rest_framework.authtoken.models import Token

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from contracts.models import Category, Contract, Tag
from letters.models import Letter
from providers.models import Provider

User = get_user_model()


class ProviderListAPITests(APITestCase):
    def setUp(self):
        self.url = reverse("api:provider-list")
        Provider.objects.create(name="Allianz", kind=Provider.Kind.INSURANCE)
        Provider.objects.create(name="Telekom", kind=Provider.Kind.INTERNET)
        Provider.objects.create(name="ING", kind=Provider.Kind.BANK)

    def test_anonymous_gets_200_and_count(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)

    def test_search_filters_by_name(self):
        response = self.client.get(self.url, {"search": "tele"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Telekom")

    def test_ordering_descending_by_name(self):
        response = self.client.get(self.url, {"ordering": "-name"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["name"], "Telekom")

    def test_bad_ordering_returns_200(self):
        response = self.client.get(self.url, {"ordering": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["name"], "Allianz")


class ContractAPITests(APITestCase):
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

        self.category_a = Category.objects.create(name="Cat A", user=self.user_a)
        self.category_b = Category.objects.create(name="Cat B", user=self.user_b)

        self.contract_a = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract A",
            start_date=timezone.localdate(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("9.99"),
        )
        self.contract_b = Contract.objects.create(
            user=self.user_b,
            category=self.category_b,
            name="Contract B",
            start_date=timezone.localdate(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("19.99"),
        )

    def test_anonymous_list_returns_403(self):
        response = self.client.get(reverse("api:contract-list"))
        self.assertEqual(response.status_code, 403)

    def test_list_shows_only_own_contracts(self):
        self.client.force_login(self.user_a)
        response = self.client.get(reverse("api:contract-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Contract A")

    def test_own_detail_returns_200(self):
        self.client.force_login(self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_a.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Contract A")

    def test_other_users_detail_returns_404(self):
        self.client.force_login(self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_b.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_no_owner_field_in_response(self):
        self.client.force_login(self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_a.pk})
        )
        self.assertNotIn("user", response.data)


class LetterStatusAPITests(APITestCase):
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
        self.letter = Letter.objects.create(
            title="Kündigung Vodafone",
            sender="Vodafone",
            received_on=timezone.localdate(),
            user=self.user_a,
            status=Letter.Status.OPEN,
        )

    def _url(self):
        return reverse("api:letter-status", kwargs={"pk": self.letter.pk})

    def test_owner_patch_valid_status(self):
        self.client.force_login(self.user_a)
        response = self.client.patch(
            self._url(), {"status": Letter.Status.ANSWERED.value}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.letter.refresh_from_db()
        self.assertEqual(self.letter.status, Letter.Status.ANSWERED)

    def test_other_user_gets_404(self):
        self.client.force_login(self.user_b)
        response = self.client.patch(
            self._url(), {"status": Letter.Status.ANSWERED.value}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.letter.refresh_from_db()
        self.assertEqual(self.letter.status, Letter.Status.OPEN)

    def test_owner_bad_status_returns_400(self):
        self.client.force_login(self.user_a)
        response = self.client.patch(
            self._url(), {"status": "banana"}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.data)
        self.letter.refresh_from_db()
        self.assertEqual(self.letter.status, Letter.Status.OPEN)

    def test_anonymous_gets_403(self):
        response = self.client.patch(
            self._url(), {"status": Letter.Status.ANSWERED.value}, format="json"
        )
        self.assertEqual(response.status_code, 403)


class ContractWriteAPITests(APITestCase):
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

        self.category_a = Category.objects.create(name="Cat A", user=self.user_a)
        self.category_b = Category.objects.create(name="Cat B", user=self.user_b)
        self.tag_a = Tag.objects.create(name="Tag A", user=self.user_a)
        self.tag_b = Tag.objects.create(name="Tag B", user=self.user_b)
        self.provider = Provider.objects.create(
            name="Vodafone", kind=Provider.Kind.INTERNET
        )

        self.contract_a = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract A",
            start_date=timezone.localdate(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("9.99"),
        )
        self.contract_b = Contract.objects.create(
            user=self.user_b,
            category=self.category_b,
            name="Contract B",
            start_date=timezone.localdate(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("19.99"),
        )

    def _payload(self):
        return {
            "name": "New Contract",
            "category": self.category_a.pk,
            "provider": self.provider.pk,
            "tags": [self.tag_a.pk],
            "start_date": "2026-01-01",
            "first_term_months": 12,
            "renewal_term_months": 12,
            "notice_period_days": 30,
            "monthly_cost": "29.99",
        }

    def test_create_valid_returns_201(self):
        self.client.force_login(self.user_a)
        payload = self._payload()
        response = self.client.post(
            reverse("api:contract-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, 201)
        self.assertIn("id", response.data)
        new_contract = Contract.objects.get(pk=response.data["id"])
        self.assertEqual(new_contract.user, self.user_a)
        self.assertIn(self.tag_a, new_contract.tags.all())

    def test_create_with_other_users_category_returns_400(self):
        self.client.force_login(self.user_a)
        payload = self._payload()
        payload["category"] = self.category_b.pk
        count_before = Contract.objects.count()
        response = self.client.post(
            reverse("api:contract-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("category", response.data)
        self.assertEqual(Contract.objects.count(), count_before)

    def test_create_with_other_users_tag_returns_400(self):
        self.client.force_login(self.user_a)
        payload = self._payload()
        payload["tags"] = [self.tag_b.pk]
        count_before = Contract.objects.count()
        response = self.client.post(
            reverse("api:contract-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("tags", response.data)
        self.assertEqual(Contract.objects.count(), count_before)

    def test_create_negative_cost_returns_400(self):
        self.client.force_login(self.user_a)
        payload = self._payload()
        payload["monthly_cost"] = "-5"
        count_before = Contract.objects.count()
        response = self.client.post(
            reverse("api:contract-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("monthly_cost", response.data)
        self.assertEqual(Contract.objects.count(), count_before)

    def test_patch_own_contract_returns_200(self):
        self.client.force_login(self.user_a)
        response = self.client.patch(
            reverse("api:contract-detail", kwargs={"pk": self.contract_a.pk}),
            {"monthly_cost": "49.99"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.contract_a.refresh_from_db()
        self.assertEqual(self.contract_a.monthly_cost, Decimal("49.99"))

    def test_patch_other_users_contract_returns_404(self):
        self.client.force_login(self.user_a)
        response = self.client.patch(
            reverse("api:contract-detail", kwargs={"pk": self.contract_b.pk}),
            {"monthly_cost": "49.99"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.contract_b.refresh_from_db()
        self.assertEqual(self.contract_b.monthly_cost, Decimal("19.99"))

    def test_delete_other_users_contract_returns_404(self):
        self.client.force_login(self.user_a)
        response = self.client.delete(
            reverse("api:contract-detail", kwargs={"pk": self.contract_b.pk})
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Contract.objects.filter(pk=self.contract_b.pk).exists())

    def test_anonymous_post_returns_403(self):
        payload = self._payload()
        count_before = Contract.objects.count()
        response = self.client.post(
            reverse("api:contract-list"), payload, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Contract.objects.count(), count_before)


class StatsAPITests(APITestCase):
    def setUp(self):
        today = timezone.localdate()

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
        self.category_a = Category.objects.create(name="Stats A", user=self.user_a)
        self.category_b = Category.objects.create(name="Stats B", user=self.user_b)

        self.contract_a1 = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract A1",
            start_date=today,
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("9.99"),
        )
        self.contract_a2 = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract TV",
            start_date=today + timedelta(days=30),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("20.01"),
        )
        self.contract_a3 = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract Wifi",
            start_date=today,
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("999.99"),
            is_active=False,
        )
        self.contract_b1 = Contract.objects.create(
            user=self.user_b,
            category=self.category_b,
            name="Contract B1",
            start_date=today,
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("500.00"),
        )

    def _url(self):
        return reverse("api:stats")

    def test_anonymous_returns_403(self):
        response = self.client.get(self._url())
        self.assertEqual(response.status_code, 403)

    def test_no_contracts_returns_zero(self):
        empty_user = User.objects.create_user(
            username="user_test_empty",
            email="user_test_empty@example.com",
            password="user_test_empty_123",
        )
        self.client.force_login(empty_user)
        response = self.client.get(self._url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["active_contracts"], 0)
        self.assertEqual(response.data["total_monthly_cost"], "0.00")
        self.assertIsNone(response.data["next_deadline"])

    def test_counts_only_own_active_contracts(self):
        self.client.force_login(self.user_a)
        response = self.client.get(self._url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["active_contracts"], 2)

    def test_total_monthly_cost(self):
        self.client.force_login(self.user_a)
        response = self.client.get(self._url())
        self.assertEqual(response.data["total_monthly_cost"], "30.00")

    def test_next_deadline_is_nearest(self):
        self.client.force_login(self.user_a)
        response = self.client.get(self._url())
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.data["next_deadline"])
        self.assertEqual(
            response.data["next_deadline"]["name"], "Contract A1"
        )
        expected_date = self.contract_a1.last_day_to_cancel(
            today=timezone.localdate()
        ).isoformat()
        self.assertEqual(response.data["next_deadline"]["date"], expected_date)

class TokenAuthAPITests(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="token_a",
            email="token_a@example.com",
            password="token_a_123!",
        )
        self.user_b = User.objects.create_user(
            username="token_b",
            email="token_b@example.com",
            password="token_b_123!",
        )
        category_a = Category.objects.create(name="Cat A", user=self.user_a)
        category_b = Category.objects.create(name="Cat B", user=self.user_b)
        self.contract_a = Contract.objects.create(
            user=self.user_a,
            category=category_a,
            name="A gym",
            start_date=date(2026, 1, 1),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("20.00"),
        )
        self.contract_b = Contract.objects.create(
            user=self.user_b,
            category=category_b,
            name="B gym",
            start_date=date(2026, 1, 1),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("30.00"),
        )
        self.token_url = reverse("api:token")
        self.list_url = reverse("api:contract-list")

    def test_valid_login_returns_token(self):
        response = self.client.post(
            self.token_url, {"username": "token_a", "password": "token_a_123!"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["token"], Token.objects.get(user=self.user_a).key)

    def test_wrong_password_returns_400(self):
        response = self.client.post(
            self.token_url, {"username": "token_a", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("token", response.data)

    def test_token_lists_only_own_contracts(self):
        token = Token.objects.create(user=self.user_a)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        names = [contract["name"] for contract in response.data["results"]]
        self.assertEqual(names, ["A gym"])

    def test_token_other_users_contract_returns_404(self):
        token = Token.objects.create(user=self.user_a)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        url = reverse("api:contract-detail", kwargs={"pk": self.contract_b.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_invalid_token_is_refused(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 403)

    def test_token_can_create_contract_without_csrf(self):
        token = Token.objects.create(user=self.user_a)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
        category = Category.objects.get(user=self.user_a)
        response = self.client.post(self.list_url, {
            "name": "Token contract",
            "category": category.pk,
            "start_date": "2026-02-01",
            "first_term_months": 12,
            "notice_period_days": 30,
            "monthly_cost": "15.00",
        })
        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Contract.objects.filter(user=self.user_a, name="Token contract").exists()
        )