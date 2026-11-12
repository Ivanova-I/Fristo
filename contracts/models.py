from django.db import models
from django.db.models.functions import Lower
from django.conf import settings
from django.utils.translation import gettext_lazy as _


class Category(models.Model):
    class Color(models.TextChoices):
        RED = 'red', _('Red')
        ORANGE = 'orange', _('Orange')
        GREEN = 'green', _('Green')
        YELLOW = 'yellow', _('Yellow')
        BLUE = 'blue', _('Blue')
        MAGENTA = 'magenta', _('Magenta')
        PURPLE = 'purple', _('Purple')
        GRAY = 'gray', _('Gray')

    class Icon(models.TextChoices):
        HEART = 'heart', _('Heart')
        HOUSE = 'house', _('House')
        FOOD = 'food', _('Food')
        LETTER = 'letter', _('Letter')
        BOOK = 'book', _('Book')
        CARD = 'card', _('Card')
        CAR = 'car', _('Car')
        PHONE = 'phone', _('Phone')
        PAPER = 'paper', _('Paper')
        MUSIC = 'music', _('Music')

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='categories',
                             verbose_name=_('user'))

    name = models.CharField(verbose_name=_('name'), max_length=60)
    color = models.CharField(verbose_name=_('color'), max_length=20,
                             choices=Color.choices, default=Color.GRAY)
    icon = models.CharField(verbose_name=_('icon'), max_length=20, choices=Icon.choices, default=Icon.HEART)

    class Meta:
        ordering = ('name',)
        verbose_name = _('category')
        verbose_name_plural = _('categories')
        constraints = [models.UniqueConstraint('user', Lower('name'), name='unique_category_name_user')]

    def __str__(self):
        return self.name


class Tag(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name='tags',
                             verbose_name=_('user'))

    name = models.CharField(verbose_name=_('name'), max_length=60)

    class Meta:
        ordering = ('name',)
        verbose_name = _('tag')
        verbose_name_plural = _('tags')
        constraints = [models.UniqueConstraint('user', Lower('name'), name='unique_tag_name_user')]

    def __str__(self):
        return self.name
