from django.urls import path

from .views import ContractListView, ContractDetailView, ContractCreateView, ContractUpdateView, ContractDeleteView

app_name = 'contracts'

urlpatterns = [
    path('', ContractListView.as_view(), name='contract-list'),
    path("<int:pk>/", ContractDetailView.as_view(), name="contract-detail"),
    path('create/', ContractCreateView.as_view(), name='contract-create'),
    path("<int:pk>/edit/", ContractUpdateView.as_view(), name="contract-update"),
    path("<int:pk>/delete/", ContractDeleteView.as_view(), name="contract-delete"),

]
