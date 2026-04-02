from rest_framework import serializers
from .models import (
    DashboardStat,
    Investments,
    Deposit,
    Withdrawal,
    Earning,
    Referral,
    InvestmentPlan,
    TransactionLogs,
)

class ActiveInvestmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Investments
        fields = ["id", "plan", "amount", "roi", "start_date", "end_date", "status"]

class DashboardSerializer(serializers.ModelSerializer):
    active_investments = ActiveInvestmentSerializer(many=True, read_only=True)

    class Meta:
        model = DashboardStat
        fields = [
            "balance",
            "total_investments",
            "total_deposits",
            "total_withdrawals",
            "total_referral_bonus",
            "total_earnings",
            "updated_at",
            "active_investments",
        ]
        

class TransactionLogSerializer(serializers.ModelSerializer):
    transaction_type_display = serializers.CharField(
        source="get_transaction_type_display", read_only=True
    )
    status_display = serializers.CharField(
        source="get_status_display", read_only=True
    )

    class Meta:
        model = TransactionLogs
        fields = [
            "id",
            "transaction_type",
            "transaction_type_display",
            "reference_id",
            "amount",
            "status",
            "status_display",
            "created_at",
        ]

class InvestmentPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvestmentPlan
        fields = ['id', 'name', 'roi', 'min_amount', 'max_amount', 'duration_days']


class InvestmentSerializer(serializers.ModelSerializer):
    plan = serializers.PrimaryKeyRelatedField(queryset=InvestmentPlan.objects.all())

    class Meta:
        model = Investments
        fields = ['id', 'plan', 'amount', 'roi', 'profit', 'start_date', 'end_date', 'status']
        read_only_fields = ['profit', 'start_date', 'end_date', 'status']