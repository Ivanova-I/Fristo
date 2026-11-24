from django.urls import path

from .views import (LetterListView, LetterDetailView, LetterCreateView,
                    LetterUpdateView, LetterDeleteView,
                    )

app_name = "letters"

urlpatterns = [
    path("", LetterListView.as_view(), name="letter-list"),
    path("<int:pk>/", LetterDetailView.as_view(), name="letter-detail"),
    path("create/", LetterCreateView.as_view(), name="letter-create"),
    path("<int:pk>/edit/", LetterUpdateView.as_view(), name="letter-update"),
    path("<int:pk>/delete/", LetterDeleteView.as_view(), name="letter-delete"),
    ]