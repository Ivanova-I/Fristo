from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase

from contracts.models import Category, Contract, Tag
from providers.models import Provider
from letters.models import Letter

User = get_user_model()


class ProviderListAPITests(APITestCase):
    def setUp(self):
        self.url = reverse("api:provider-list")
        Provider.objects.create(name="Alpha", kind=Provider.Kind.INSURANCE)
        Provider.objects.create(name="Beta", kind=Provider.Kind.INTERNET)
        Provider.objects.create(name="Gamma", kind=Provider.Kind.BANK)

    def test_anonymous_gets_200_and_count(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 3)

    def test_search_filters_by_name(self):
        response = self.client.get(self.url, {"search": "bet"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Beta")

    def test_ordering_descending_by_name(self):
        response = self.client.get(self.url, {"ordering": "-name"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["name"], "Gamma")

    def test_bad_ordering_returns_200(self):
        response = self.client.get(self.url, {"ordering": "abc"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["name"], "Alpha")


class ContractAPITests(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="user_a", email="a@example.com", password="pass1234"
        )
        self.user_b = User.objects.create_user(
            username="user_b", email="b@example.com", password="pass1234"
        )

        self.category_a = Category.objects.create(name="Cat A", user=self.user_a)
        self.category_b = Category.objects.create(name="Cat B", user=self.user_b)

        self.contract_a = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract A",
            start_date=date.today(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("9.99"),
        )
        self.contract_b = Contract.objects.create(
            user=self.user_b,
            category=self.category_b,
            name="Contract B",
            start_date=date.today(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("19.99"),
        )

    def test_anonymous_list_returns_403(self):
        response = self.client.get(reverse("api:contract-list"))
        self.assertEqual(response.status_code, 403)

    def test_list_shows_only_own_contracts(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get(reverse("api:contract-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["name"], "Contract A")

    def test_own_detail_returns_200(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_a.pk})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["name"], "Contract A")

    def test_other_users_detail_returns_404(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_b.pk})
        )
        self.assertEqual(response.status_code, 404)

    def test_no_owner_field_in_response(self):
        self.client.force_authenticate(user=self.user_a)
        response = self.client.get(
            reverse("api:contract-detail", kwargs={"pk": self.contract_a.pk})
        )
        self.assertNotIn("user", response.data)

class LetterStatusAPITests(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username="letter_a", email="la@example.com", password="pass1234"
        )
        self.user_b = User.objects.create_user(
            username="letter_b", email="lb@example.com", password="pass1234"
        )
        self.letter = Letter.objects.create(
            title="Kündigung Vodafone",
            sender="Vodafone",
            received_on=date.today(),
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
            username="write_a", email="wa@example.com", password="pass1234"
        )
        self.user_b = User.objects.create_user(
            username="write_b", email="wb@example.com", password="pass1234"
        )

        self.category_a = Category.objects.create(name="Cat A", user=self.user_a)
        self.category_b = Category.objects.create(name="Cat B", user=self.user_b)
        self.tag_a = Tag.objects.create(name="Tag A", user=self.user_a)
        self.tag_b = Tag.objects.create(name="Tag B", user=self.user_b)
        self.provider = Provider.objects.create(name="Vodafone", kind=Provider.Kind.INTERNET)

        self.contract_a = Contract.objects.create(
            user=self.user_a,
            category=self.category_a,
            name="Contract A",
            start_date=date.today(),
            first_term_months=12,
            notice_period_days=30,
            monthly_cost=Decimal("9.99"),
        )
        self.contract_b = Contract.objects.create(
            user=self.user_b,
            category=self.category_b,
            name="Contract B",
            start_date=date.today(),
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