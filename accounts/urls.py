from django.urls import path
from django.contrib.auth.views import LogoutView
from .views import (Login,
                    UserRegisterView,
                    ProfileView,
                    ProfileEditView,
                    ProfileDeleteView,
                    UserPasswordChangeView,
                    UserPasswordChangeDoneView,
                    UserPasswordResetView,
                    UserPasswordResetDoneView,
                    UserPasswordResetConfirmView,
                    UserPasswordResetCompleteView)

urlpatterns = [
    path("login/", Login.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("register/", UserRegisterView.as_view(), name="register"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("profile/edit/", ProfileEditView.as_view(), name="profile_edit"),
    path("profile/delete/", ProfileDeleteView.as_view(), name="profile_delete"),
    path("profile/password/", UserPasswordChangeView.as_view(), name="password_change"),
    path("profile/password/done/", UserPasswordChangeDoneView.as_view(), name="password_change_done"),
    path("password/reset/", UserPasswordResetView.as_view(), name="password_reset"),
    path("password/reset/done/", UserPasswordResetDoneView.as_view(), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", UserPasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("reset/done/", UserPasswordResetCompleteView.as_view(), name="password_reset_complete"),
]
