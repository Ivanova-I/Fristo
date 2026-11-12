from django.db import models
from django.db.models.functions import Lower
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _


class Provider(models.Model):
    class Kind(models.TextChoices):
        INSURANCE = 'insurance', _('Insurance')
        INTERNET = 'internet', _('Internet')
        TELEPHONE = 'telephone', _('Telephone')
        ELECTRICITY = 'electricity', _('Electricity')
        LEASE_AGREEMENT = 'lease_agreement', _('Lease Agreement')
        GARAGE = 'garage', _('Garage')
        SPORTS = 'sports', _('Sports')
        BANK = 'bank', _('Bank')
        DAYCARE = 'daycare', _('Daycare')
        OTHER = 'other', _('Other')

    name = models.CharField(verbose_name=_('name'), max_length=100)
    slug = models.SlugField(verbose_name=_('slug'), unique=True, blank=True)
    website = models.URLField(verbose_name=_('website'), blank=True)
    cancellation_address = models.TextField(verbose_name=_('cancellation address'), blank=True)
    kind = models.CharField(verbose_name=_('kind'), max_length=20, choices=Kind.choices, default=Kind.OTHER)

    class Meta:
        ordering = ('name',)
        verbose_name = _('provider')
        verbose_name_plural = _('providers')
        constraints = [models.UniqueConstraint(Lower('name'), name='unique_provider_name')]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('providers:provider-detail', kwargs={'slug': self.slug})

    def __str__(self):
        return self.name