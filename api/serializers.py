from rest_framework import serializers

from contracts.models import Contract
from letters.models import Letter
from providers.models import Provider


class ProviderSerializer(serializers.ModelSerializer):
    kind_display = serializers.CharField(
        source="get_kind_display", read_only=True
    )

    class Meta:
        model = Provider
        fields = ["name", "slug", "website", "cancellation_address",
                  "kind", "kind_display"]
        read_only_fields = ["slug"]


class ContractSerializer(serializers.ModelSerializer):
    category = serializers.StringRelatedField(read_only=True)
    provider = serializers.StringRelatedField(read_only=True)
    tags = serializers.StringRelatedField(many=True, read_only=True)
    days_left = serializers.IntegerField(read_only=True, allow_null=True)
    last_day_to_cancel = serializers.DateField(read_only=True, allow_null=True)

    class Meta:
        model = Contract
        fields = [
            "id",
            "name",
            "category",
            "provider",
            "tags",
            "start_date",
            "first_term_months",
            "renewal_term_months",
            "notice_period_days",
            "monthly_cost",
            "is_active",
            "notes",
            "created_at",
            "days_left",
            "last_day_to_cancel",
        ]

class LetterStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Letter
        fields = ["id", "title", "status"]
        read_only_fields = ["id", "title"]