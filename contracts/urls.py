from django.urls import path

from .views import (ContractListView, ContractDetailView, ContractCreateView,
                    ContractUpdateView, ContractDeleteView,
                    CategoryCreateView, CategoryListView,
                    CategoryUpdateView, CategoryDeleteView, TagListView, TagCreateView, TagUpdateView, TagDeleteView)

app_name = 'contracts'

urlpatterns = [
    path('', ContractListView.as_view(), name='contract-list'),
    path("<int:pk>/", ContractDetailView.as_view(), name="contract-detail"),
    path('create/', ContractCreateView.as_view(), name='contract-create'),
    path("<int:pk>/edit/", ContractUpdateView.as_view(), name="contract-update"),
    path("<int:pk>/delete/", ContractDeleteView.as_view(), name="contract-delete"),
    path('categories/', CategoryListView.as_view(), name='category-list'),
    path('categories/add/', CategoryCreateView.as_view(), name='category-create'),
    path('categories/<int:pk>/edit/', CategoryUpdateView.as_view(), name='category-update'),
    path('categories/<int:pk>/delete/', CategoryDeleteView.as_view(), name='category-delete'),
    path('tags/', TagListView.as_view(), name='tag-list'),
    path('tags/add/', TagCreateView.as_view(), name='tag-create'),
    path('tags/<int:pk>/edit/', TagUpdateView.as_view(), name='tag-update'),
    path('tags/<int:pk>/delete/', TagDeleteView.as_view(), name='tag-delete'),
]
