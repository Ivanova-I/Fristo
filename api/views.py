from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.generics import ListAPIView, RetrieveAPIView, UpdateAPIView
from rest_framework.permissions import AllowAny

from contracts.models import Contract
from letters.models import Letter
from providers.models import Provider

from .serializers import ContractSerializer, ProviderSerializer, LetterStatusSerializer


class ProviderListAPIView(ListAPIView):
    queryset = Provider.objects.all()
    serializer_class = ProviderSerializer
    permission_classes = [AllowAny]
    filter_backends = [SearchFilter, OrderingFilter]
    search_fields = ["name"]
    ordering_fields = ["name", "kind"]

class OwnedContractMixin:
    """Filters the queryset to the requesting user's contracts."""

    def get_queryset(self):
        return (
            Contract.objects.filter(user=self.request.user)
            .select_related("category", "provider")
            .prefetch_related("tags")
        )


class ContractListAPIView(OwnedContractMixin, ListAPIView):
    serializer_class = ContractSerializer


class ContractDetailAPIView(OwnedContractMixin, RetrieveAPIView):
    serializer_class = ContractSerializer

class LetterStatusAPIView(UpdateAPIView):
    serializer_class = LetterStatusSerializer
    http_method_names = ["patch", "options"]

    def get_queryset(self):
        return Letter.objects.filter(user=self.request.user)