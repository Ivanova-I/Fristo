from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django import forms
from django.utils.translation import gettext_lazy as _

User = get_user_model()


class UserRegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')
        help_texts = {'email': _('We send your deadline reminders to this address.'),
                      'username': _('The name you log in with. Letters, numbers and @ . + - _ only')}
        widgets = {'username': forms.TextInput(attrs={'placeholder': 'example_name'}),
                   'email': forms.EmailInput(attrs={'placeholder': 'example@email.com'})}

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        already_exists = (User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
                          .exists())
        if already_exists:
            raise forms.ValidationError(_('Email address already exists.'))
        return email


class ProfileEditForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].disabled = True

    class Meta:
        model = User
        fields = ['username', 'email', 'reminder_days_before']

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        already_exists = (User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
                          .exists())
        if already_exists:
            raise forms.ValidationError(_('Email address already exists.'))
        return email
