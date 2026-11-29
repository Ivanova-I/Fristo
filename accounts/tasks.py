from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import send_mail


@shared_task
def send_welcome_email(user_id):
    User = get_user_model()
    user = User.objects.get(pk=user_id)
    send_mail(
        subject="Welcome!",
        message=f"Hi {user.username},\n\nWelcome to Fristo! Your account is ready.",
        from_email=None,
        recipient_list=[user.email],
    )
