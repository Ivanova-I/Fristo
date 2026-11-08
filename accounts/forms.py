from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django import forms


class UserRegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')
        help_texts = {'email': 'We send your deadline reminders to this address.',
                      'username': 'The name you log in with. Letters, numbers and @ . + - _ only'}
        widgets = {'username': forms.TextInput(attrs={'placeholder': 'example_name'}),
                   'email': forms.EmailInput(attrs={'placeholder': 'example@email.com'}), }
