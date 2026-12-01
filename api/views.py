from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView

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


class StatsAPIView(APIView):
    def get(self, request):
        contracts = Contract.objects.filter(user=request.user, is_active=True)

        active_contracts = contracts.count()

        agg = contracts.aggregate(total=Sum("monthly_cost"))
        total_monthly_cost = f"{agg['total'] or Decimal('0'):.2f}"

        today = timezone.localdate()
        nearest = None
        nearest_contract = None
        for contract in contracts:
            deadline = contract.last_day_to_cancel(today=today)
            if deadline is not None and deadline >= today:
                if nearest is None or deadline < nearest:
                    nearest = deadline
                    nearest_contract = contract

        next_deadline = None
        if nearest_contract is not None:
            next_deadline = {
                "name": nearest_contract.name,
                "date": nearest.isoformat(),
            }

        return Response({
            "active_contracts": active_contracts,
            "total_monthly_cost": total_monthly_cost,
            "next_deadline": next_deadline,
        })
