from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class ReminderLog(models.Model):
    class Kind(models.TextChoices):
        CONTRACT = "contract", _("Contract")
        LETTER = "letter", _("Letter")

    kind = models.CharField(
        _("kind"),
        max_length=10,
        choices=Kind.choices,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reminder_logs",
        verbose_name=_("user"),
    )
    object_id = models.PositiveIntegerField(
        _("object ID"),
    )
    days_before = models.PositiveSmallIntegerField(
        _("days before"),
    )
    deadline = models.DateField(
        _("deadline"),
    )
    sent_at = models.DateTimeField(
        _("sent at"),
        auto_now_add=True,
    )

    class Meta:
        ordering = ["-sent_at"]
        verbose_name = _("reminder log")
        verbose_name_plural = _("reminder logs")
        constraints = [
            models.UniqueConstraint(
                fields=["kind", "object_id", "deadline", "days_before"],
                name="unique_reminder_per_deadline",
            )
        ]

    def __str__(self):
        return f"{self.kind} #{self.object_id} – {self.deadline:%Y-%m-%d}"
