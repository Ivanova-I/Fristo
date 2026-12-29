from smtplib import SMTPException

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.mail import send_mail


@shared_task(
    autoretry_for=(SMTPException, OSError),
    retry_backoff=60,
    retry_backoff_max=900,
    retry_jitter=True,
    max_retries=5,
)
def send_welcome_email(user_id):
    User = get_user_model()
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return
    send_mail(
        subject="Welcome!",
        message=f"Hi {user.username},\n\nWelcome to Fristo! Your account is ready.",
        from_email=None,
        recipient_list=[user.email],
    )