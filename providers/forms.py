from django import forms
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from .models import Provider


class ProviderForm(forms.ModelForm):
    class Meta:
        model = Provider
        fields = ["name", "website", "cancellation_address", "kind"]

    def clean_name(self):
        name = self.cleaned_data["name"]
        slug = slugify(name)
        if not slug:
            raise ValidationError(
                _("Please use Latin letters or numbers in the name.")
            )
        qs = Provider.objects.filter(slug=slug)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(
                _("A provider with this name already exists.")
            )
        return name