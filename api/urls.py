from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token

from .views import ContractDetailAPIView, ContractListAPIView, ProviderListAPIView, LetterStatusAPIView, StatsAPIView

app_name = "api"

urlpatterns = [
    path("providers/", ProviderListAPIView.as_view(), name="provider-list"),
    path("contracts/", ContractListAPIView.as_view(), name="contract-list"),
    path("contracts/<int:pk>/", ContractDetailAPIView.as_view(), name="contract-detail"),
    path("letters/<int:pk>/status/", LetterStatusAPIView.as_view(), name="letter-status"),
    path("stats/", StatsAPIView.as_view(), name="stats"),
    path("token/", obtain_auth_token, name="token"),
]