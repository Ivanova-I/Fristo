from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from .models import Provider

User = get_user_model()


class ProviderTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.provider = Provider.objects.create(name="Telekom", kind=Provider.Kind.TELEPHONE)

        cls.user = User.objects.create_user(
            username="normal", email="normal@example.com", password="TestPass123!"
        )
        cls.editor = User.objects.create_user(
            username="editor", email="editor@example.com", password="TestPass123!"
        )
        # The Editors group and its permissions come from the data migrations.
        cls.editor.groups.add(Group.objects.get(name="Editors"))

        cls.list_url = reverse("providers:provider-list")
        cls.create_url = reverse("providers:provider-create")
        cls.detail_url = reverse("providers:provider-detail", kwargs={"slug": cls.provider.slug})
        cls.update_url = reverse("providers:provider-update", kwargs={"slug": cls.provider.slug})
        cls.delete_url = reverse("providers:provider-delete", kwargs={"slug": cls.provider.slug})

    def valid_data(self, **overrides):
        data = {
            "name": "Vodafone",
            "website": "https://www.vodafone.de",
            "cancellation_address": "Vodafone GmbH, 40875 Ratingen",
            "kind": Provider.Kind.INTERNET,
        }
        data.update(overrides)
        return data


class ProviderModelTests(TestCase):
    def test_slug_is_created_from_name(self):
        provider = Provider.objects.create(name="HUK Coburg")
        self.assertEqual(provider.slug, "huk-coburg")

    def test_absolute_url_uses_slug(self):
        provider = Provider.objects.create(name="Allianz")
        self.assertEqual(provider.get_absolute_url(), "/providers/allianz/")


class ProviderPublicViewTests(ProviderTestBase):
    def test_list_is_public(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Telekom")

    def test_detail_is_public(self):
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Telekom")

    def test_unknown_slug_returns_404(self):
        url = reverse("providers:provider-detail", kwargs={"slug": "does-not-exist"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_add_button_hidden_for_normal_user(self):
        self.client.force_login(self.user)
        response = self.client.get(self.list_url)
        self.assertNotContains(response, self.create_url)

    def test_add_button_shown_for_editor(self):
        self.client.force_login(self.editor)
        response = self.client.get(self.list_url)
        self.assertContains(response, self.create_url)


class ProviderPermissionTests(ProviderTestBase):
    def test_anonymous_is_redirected_to_login(self):
        for url in (self.create_url, self.update_url, self.delete_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response.url)

    def test_normal_user_gets_403(self):
        self.client.force_login(self.user)
        for url in (self.create_url, self.update_url, self.delete_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_normal_user_cannot_create_by_post(self):
        self.client.force_login(self.user)
        response = self.client.post(self.create_url, self.valid_data())
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Provider.objects.filter(name="Vodafone").exists())

    def test_normal_user_cannot_delete_by_post(self):
        self.client.force_login(self.user)
        response = self.client.post(self.delete_url)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Provider.objects.filter(pk=self.provider.pk).exists())


class ProviderEditorTests(ProviderTestBase):
    def setUp(self):
        self.client.force_login(self.editor)

    def test_editor_can_create(self):
        response = self.client.post(self.create_url, self.valid_data())
        self.assertRedirects(response, self.list_url)
        provider = Provider.objects.get(name="Vodafone")
        self.assertEqual(provider.slug, "vodafone")
        self.assertEqual(provider.kind, Provider.Kind.INTERNET)

    def test_duplicate_name_is_refused_case_insensitive(self):
        response = self.client.post(self.create_url, self.valid_data(name="telekom"))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "name", "A provider with this name already exists."
        )
        self.assertEqual(Provider.objects.count(), 1)

    def test_name_without_latin_letters_is_refused(self):
        response = self.client.post(self.create_url, self.valid_data(name="Телеком"))
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"], "name", "Please use Latin letters or numbers in the name."
        )

    def test_invalid_website_shows_error(self):
        response = self.client.post(self.create_url, self.valid_data(website="not a url"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors.get("website"))
        self.assertFalse(Provider.objects.filter(name="Vodafone").exists())

    def test_editor_can_update(self):
        response = self.client.post(
            self.update_url,
            self.valid_data(name="Telekom", website="https://www.telekom.de"),
        )
        self.provider.refresh_from_db()
        self.assertRedirects(response, self.provider.get_absolute_url())
        self.assertEqual(self.provider.website, "https://www.telekom.de")

    def test_update_keeps_own_name_allowed(self):
        # Saving a provider with its own name must not count as a duplicate.
        response = self.client.post(self.update_url, self.valid_data(name="Telekom"))
        self.assertEqual(response.status_code, 302)

    def test_editor_can_delete(self):
        response = self.client.post(self.delete_url)
        self.assertRedirects(response, self.list_url)
        self.assertFalse(Provider.objects.filter(pk=self.provider.pk).exists())
