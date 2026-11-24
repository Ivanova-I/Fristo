from datetime import date
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class Letter(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", _("Open")
        ANSWERED = "answered", _("Answered")
        DONE = "done", _("Done")

    title = models.CharField(_("Title"), max_length=200)
    sender = models.CharField(_("Sender"), max_length=200)
    received_on = models.DateField(_("Received on"))
    respond_by = models.DateField(_("Respond by"), null=True, blank=True)
    responded_on = models.DateField(_("Responded on"), null=True, blank=True)
    status = models.CharField(_("Status"), max_length=20, choices=Status.choices, default=Status.OPEN)
    notes = models.TextField(_("Notes"), blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.CASCADE,
                             verbose_name=_("User"),
                             related_name="letters")
    contracts = models.ManyToManyField("contracts.Contract",
                                       blank=True,
                                       verbose_name=_("Contracts"),
                                       related_name="letters")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = [models.F("respond_by").asc(nulls_last=True), "received_on"]
        verbose_name = _("Letter")
        verbose_name_plural = _("Letters")

    def __str__(self):
        return self.title

    def clean(self):
        if self.respond_by and self.received_on and self.respond_by < self.received_on:
            raise ValidationError({"respond_by": _("Must not be before the received date.")})

    def get_absolute_url(self):
        return reverse("letters:letter-detail", kwargs={"pk": self.pk})

    @property
    def is_overdue(self):
        return (
                self.respond_by is not None
                and self.respond_by < date.today()
                and self.status == self.Status.OPEN
        )
