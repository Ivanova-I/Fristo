from django.contrib.auth.models import AbstractUser
from django.db import models


class AppUser(AbstractUser):
    email = models.EmailField(unique=True,
                              error_messages={'unique': 'A user with that email already exists.'}, )
    reminder_days_before = models.PositiveSmallIntegerField(default=14,
                                                            help_text='How many days before the deadline Fristo should send you a reminder.')

    def __str__(self):
        return self.username
