from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model


class UserRegisterForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username', 'email')
        help_texts = {'email': 'We send your deadline reminders to this address.'}
