from django.test import TestCase
from django.contrib.auth import get_user_model
from .forms import UserRegisterForm

User = get_user_model()

class DuplicateEmail(TestCase):
    def setUp(self):
        User.objects.create_user(
            username='anna',
            email='anna@example.com',
            password='aNna!23@')

    def test_duplicate_email_rejected_case_insensitive(self):
        form = UserRegisterForm(
            data={
                'username': 'anna1',
                'email': 'ANNA@Example.com',
                'password1' : 'aNna!23@',
                'password2' : 'aNna!23@',
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)