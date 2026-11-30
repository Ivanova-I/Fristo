from django.urls import path

from .views import ContractDetailAPIView, ContractListAPIView, ProviderListAPIView

app_name = "api"

urlpatterns = [
    path("providers/", ProviderListAPIView.as_view(), name="provider-list"),
    path("contracts/", ContractListAPIView.as_view(), name="contract-list"),
    path("contracts/<int:pk>/", ContractDetailAPIView.as_view(), name="contract-detail"),
]