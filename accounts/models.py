from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _


class AppUser(AbstractUser):
    email = models.EmailField(unique=True,
                              error_messages={'unique': _('A user with that email already exists.')}, )
    reminder_days_before = models.PositiveSmallIntegerField(default=14,
                                                            help_text=_(
                                                                'How many days before the deadline Fristo should send you a reminder.'),
                                                            validators=[MinValueValidator(3,
                                                                                          message=_(
                                                                                              'Choose between 3 and 60 days')),
                                                                        MaxValueValidator(60,
                                                                                          message=_(
                                                                                              'Choose between 3 and 60 days'))])
    avatar = models.ImageField(upload_to='avatars/', blank=True,
                               help_text=_('Optional. JPG or PNG'))

    def __str__(self):
        return self.username
