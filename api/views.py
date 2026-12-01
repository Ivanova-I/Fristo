from rest_framework import permissions
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import (
    ListAPIView,
    ListCreateAPIView,
    RetrieveUpdateDestroyAPIView,
    UpdateAPIView,
)
from rest_framework.permissions import AllowAny

from contracts.models import Contract
from letters.models import Letter
from providers.models import Provider

from .serializers import (
    ContractSerializer,
    ContractWriteSerializer,
    LetterStatusSerializer,
    ProviderSerializer,
)


class ProviderListAPIView(ListAPIView):
    queryset = Provider.objects.all()
    serializer_class = ProviderSerializer
    permission_classes = [AllowAny]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["name", "kind"]


class OwnedContractMixin:
    def get_queryset(self):
        return (
            Contract.objects.filter(user=self.request.user)
            .select_related("category", "provider")
            .prefetch_related("tags")
        )

    def get_serializer_class(self):
        if self.request.method in permissions.SAFE_METHODS:
            return ContractSerializer
        return ContractWriteSerializer


class ContractListAPIView(OwnedContractMixin, ListCreateAPIView):
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ContractDetailAPIView(OwnedContractMixin, RetrieveUpdateDestroyAPIView):
    pass


class LetterStatusAPIView(UpdateAPIView):
    serializer_class = LetterStatusSerializer
    http_method_names = ["patch", "options"]

    def get_queryset(self):
        return Letter.objects.filter(user=self.request.user)