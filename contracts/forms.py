from datetime import timedelta

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from .models import Contract, Category, Tag


class ContractForm(forms.ModelForm):
    class Meta:
        model = Contract
        fields = [
            "name",
            "provider",
            "category",
            "tags",
            "start_date",
            "first_term_months",
            "renewal_term_months",
            "notice_period_days",
            "monthly_cost",
            "is_active",
            "notes",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": _("e.g. VODAFONE 250 Mbit")}
            ),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
            "monthly_cost": forms.NumberInput(
                attrs={"placeholder": _("0.00")}
            ),
        }
        help_texts = {
            "first_term_months": _("How long the initial contract lasts."),
            "renewal_term_months": _("Leave empty if the contract does not renew automatically."),
            "notice_period_days": _("Days before the end you must cancel."),
        }
        error_messages = {
            "monthly_cost": {
                "min_value": _("Cost can't be negative."),
            },
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = self.user.categories.all()
        self.fields["tags"].queryset = self.user.tags.all()

    def clean_start_date(self):
        start_date = self.cleaned_data.get("start_date")
        if start_date:
            min_date = timezone.localdate() - timedelta(days=365 * 50)
            if start_date < min_date:
                raise ValidationError(
                    _("Start date can't be more than 50 years in the past.")
                )
        return start_date

    def clean(self):
        cleaned_data = super().clean()
        notice_days = cleaned_data.get("notice_period_days")
        first_term = cleaned_data.get("first_term_months")
        if notice_days is not None and first_term is not None:
            if notice_days > first_term * 30:
                self.add_error("notice_period_days", _("Notice period can't be longer than the first term."), )
        return cleaned_data


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "color", "icon"]
        labels = {
            "name": _("Name"),
            "color": _("Color"),
            "icon": _("Icon"),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["name"].widget.attrs["placeholder"] = _("e.g. Internet")
        self.fields["icon"].help_text = _("Shown next to the category name.")

    def clean_name(self):
        name = self.cleaned_data.get("name")
        if not name:
            return name
        qs = Category.objects.filter(user=self.user, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(_("You already have a category with that name."))
        return name


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name"]

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user")
        super().__init__(*args, **kwargs)
        self.fields["name"].widget.attrs["placeholder"] = _("e.g. Yearly")

    def clean_name(self):
        name = self.cleaned_data.get("name")
        if not name:
            return name
        qs = Tag.objects.filter(user=self.user, name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(_("You already have a tag with that name."))
        return name


class ContractSearchForm(forms.Form):
    SORT_CHOICES = [
        ("deadline", _("Deadline")),
        ("name", _("Name")),
        ("cost", _("Cost")),
    ]

    q = forms.CharField(
        required=False,
        max_length=100,
        label=_("Search"),
        widget=forms.TextInput(attrs={"placeholder": _("Name or notes")}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
        empty_label=_("All categories"),
        label=_("Category"),
    )
    tag = forms.ModelChoiceField(
        queryset=Tag.objects.none(),
        required=False,
        empty_label=_("All tags"),
        label=_("Tag"),
    )
    sort = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        initial="deadline",
        label=_("Sort by"),
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user")
        super().__init__(*args, **kwargs)

        self.fields["category"].queryset = user.categories.all()
        self.fields["tag"].queryset = user.tags.all()