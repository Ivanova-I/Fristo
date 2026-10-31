from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class AppUser(AbstractUser):
    email = models.EmailField(unique=True,
                              error_messages={'unique': 'A user with that email already exists.'}, )
    reminder_days_before = models.PositiveSmallIntegerField(default=14,
                                                            help_text='How many days before the deadline Fristo should send you a reminder.',
                                                            validators=[MinValueValidator(3, message='Choose between 3 and 60 days'),MaxValueValidator(60, message='Choose between 3 and 60 days')])

    def __str__(self):
        return self.username
