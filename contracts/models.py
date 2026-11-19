from django.db import models
from django.db.models.functions import Lower
from django.core.validators import MinValueValidator
from django.db.models import Q
from django.urls import reverse
from django.conf import settings
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    class Color(models.TextChoices):
        RED = "red", _("Red")
        ORANGE = "orange", _("Orange")
        GREEN = "green", _("Green")
        YELLOW = "yellow", _("Yellow")
        BLUE = "blue", _("Blue")
        MAGENTA = "magenta", _("Magenta")
        PURPLE = "purple", _("Purple")
        GRAY = "gray", _("Gray")

    class Icon(models.TextChoices):
        HEART = "heart", _("Heart")
        HOUSE = "house", _("House")
        FOOD = "food", _("Food")
        LETTER = "letter", _("Letter")
        BOOK = "book", _("Book")
        CARD = "card", _("Card")
        CAR = "car", _("Car")
        PHONE = "phone", _("Phone")
        PAPER = "paper", _("Paper")
        MUSIC = "music", _("Music")
        SPORT = "sport", _("Sport")
        WIFI = "wifi", _("WiFi")

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="categories",
                             verbose_name=_("user"))

    name = models.CharField(verbose_name=_("name"), max_length=60)
    color = models.CharField(verbose_name=_("color"), max_length=20,
                             choices=Color.choices, default=Color.GRAY)
    icon = models.CharField(verbose_name=_("icon"), max_length=20, choices=Icon.choices, default=Icon.HEART)

    class Meta:
        ordering = ("name",)
        verbose_name = _("category")
        verbose_name_plural = _("categories")
        constraints = [models.UniqueConstraint("user", Lower("name"), name="unique_category_name_user")]

    def __str__(self):
        return self.name


class Tag(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="tags",
                             verbose_name=_("user"))

    name = models.CharField(verbose_name=_("name"), max_length=60)

    class Meta:
        ordering = ("name",)
        verbose_name = _("tag")
        verbose_name_plural = _("tags")
        constraints = [models.UniqueConstraint("user", Lower("name"), name="unique_tag_name_user")]

    def __str__(self):
        return self.name


class Contract(models.Model):
    name = models.CharField(verbose_name=_("name"), max_length=260)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             verbose_name=_("User"),
                             related_name="contracts")
    provider = models.ForeignKey("providers.Provider", on_delete=models.SET_NULL,
                                 null=True,
                                 blank=True,
                                 verbose_name=_("Provider"),
                                 related_name="contracts"
                                 )
    category = models.ForeignKey("Category",
                                 on_delete=models.PROTECT,
                                 verbose_name=_("Category"),
                                 related_name="contracts")
    tags = models.ManyToManyField("Tag",
                                  blank=True,
                                  verbose_name=_("Tags"),
                                  related_name="contracts")
    start_date = models.DateField(verbose_name=_("Start date"))
    first_term_months = models.PositiveSmallIntegerField(
        _("First term (months)"),
        validators=[MinValueValidator(1)],
    )
    renewal_term_months = models.PositiveSmallIntegerField(_("Renewal term (months)"),
                                                           null=True, blank=True, validators=[MinValueValidator(1)])
    notice_period_days = models.PositiveSmallIntegerField(_("Notice period (days)"), )
    monthly_cost = models.DecimalField(_("Monthly cost"),
                                       max_digits=10,
                                       decimal_places=2,
                                       validators=[MinValueValidator(0)], )
    is_active = models.BooleanField(_("Active"), default=True)
    notes = models.TextField(_("Notes"), blank=True)
    created_at = models.DateTimeField(_("Created at"), auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = _("Contract")
        verbose_name_plural = _("Contracts")
        constraints = [
            models.CheckConstraint(
                condition=Q(monthly_cost__gte=0),
                name="contracts_contract_monthly_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(renewal_term_months__isnull=True)
                          | Q(renewal_term_months__gte=1),
                name="renewal_term_months_gte_1_or_null",
            ),
        ]

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self):
        return reverse("contracts:contract-detail", kwargs={"pk": self.pk})

    def term_end(self, today=None):
        if today is None:
            today = date.today()

        end = self.start_date + relativedelta(months=self.first_term_months)
        if end > today or self.renewal_term_months is None:
            return end

        k = 0
        while True:
            k += 1
            months = self.first_term_months + k * self.renewal_term_months
            end = self.start_date + relativedelta(months=months)

            if end > today:
                return end

    def last_day_to_cancel(self, today=None):
        if today is None:
            today = date.today()

        notice = timedelta(days=self.notice_period_days)
        end = self.term_end(today)

        if self.renewal_term_months is None:
            if end <= today:
                return None
            return end - notice
        last_day = end - notice
        while last_day < today:
            end = self.term_end(today=end)
            last_day = end - notice
        return last_day

    def days_left(self, today=None):
        if today is None:
            today = date.today()

        last_day = self.last_day_to_cancel(today=today)
        if last_day is None:
            return None
        return (last_day - today).days
