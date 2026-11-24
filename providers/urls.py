from django.urls import path

from .views import (ProviderListView, ProviderDetailView, ProviderCreateView, ProviderUpdateView, ProviderDeleteView,

                    )

app_name = "providers"

urlpatterns = [
    path("", ProviderListView.as_view(), name="provider-list"),
    path("create/", ProviderCreateView.as_view(), name="provider-create"),
    path("<slug:slug>/", ProviderDetailView.as_view(), name="provider-detail"),
    path("<slug:slug>/edit/", ProviderUpdateView.as_view(), name="provider-update"),
    path("<slug:slug>/delete/", ProviderDeleteView.as_view(), name="provider-delete"),

]
