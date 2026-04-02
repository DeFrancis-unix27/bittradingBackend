from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import rest_framework
import uuid

# Create your models here.


class CustomerUser(AbstractUser):
    firstname = models.CharField(max_length=20, blank=True, null=True)
    lastname = models.CharField(max_length=20, blank=True, null=True)
    phone = models.CharField(max_length=20)

    def __str__(self):
        return self.username


# models.py


class InvestmentPlan(models.Model):
    PLAN_CHOICES = [
        ("SILVER", "Silver"),
        ("GOLD", "Gold"),
        ("FOREX", "Forex"),
        ("COMPANY_SHARE", "Company Shares"),
        ("REAL_ESTATE", "Real Estate"),
    ]

    name = models.CharField(max_length=50, choices=PLAN_CHOICES, unique=True)
    roi = models.DecimalField(max_digits=5, decimal_places=2)  # e.g., 20.00 for 20%
    min_amount = models.DecimalField(max_digits=10, decimal_places=2)
    max_amount = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.PositiveIntegerField(default=2)

    def __str__(self):
        return f"{self.name} ({self.roi}% after {self.duration_days} days)"


class Investments(models.Model):
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    plan = models.ForeignKey(
        InvestmentPlan,
        on_delete=models.CASCADE,
        related_name="investments",
        default=2,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    roi = models.DecimalField(
        max_digits=5, decimal_places=2, editable=False, default=30.00
    )
    profit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0, editable=False
    )
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField(null=True, blank=True, editable=False)
    status = models.CharField(max_length=20, default="ACTIVE")

    def save(self, *args, **kwargs):
        # ✅ Convert plan name ("GOLD") to actual InvestmentPlan if necessary
        if isinstance(self.plan, str):
            try:
                self.plan = InvestmentPlan.objects.get(name=self.plan)
            except InvestmentPlan.DoesNotExist:
                raise ValueError(f"Invalid plan name: {self.plan}")

        if not self.start_date:
            self.start_date = timezone.now()

        if self.plan:
            self.roi = Decimal(str(self.plan.roi))

        if not self.roi:
            self.roi = self.plan.roi
        if not self.end_date:
            self.end_date = self.start_date + timezone.timedelta(
                days=self.plan.duration_days
            )
        self.profit = (self.amount * self.roi) / Decimal("100")
        super().save(*args, **kwargs)


class Deposit(models.Model):
    STATUS_DETAIL = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("FAILED", "Failed"),
    ]
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=200, decimal_places=2, default=0)
    method = models.CharField(
        max_length=500,
    )
    reference = models.CharField(max_length=50, unique=True, null=True, blank=True)  # 👈 use CharField
    status = models.CharField(max_length=30, choices=STATUS_DETAIL, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Deposit {self.reference} by {self.user.username}"


class Withdrawal(models.Model):
    STATUS_DETAIL = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("FAILED", "Failed"),
    ]
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    method = models.CharField(
        max_length=500,
    )
    wallet_address = models.CharField(max_length=700, default="1AYkrpNdSczDCjbevEobc9JcaF9wB21zds")
    reference_id = models.CharField(max_length=50, unique=True, null=True, blank=True)
    status = models.CharField(max_length=30, choices=STATUS_DETAIL, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Withdrawal {self.user.username} -- {self.amount}"


class Transfer(models.Model):
    sender = models.ForeignKey(
        CustomerUser, on_delete=models.CASCADE, related_name="sent_transfer"
    )
    receiver = models.ForeignKey(
        CustomerUser, on_delete=models.CASCADE, related_name="receiver_transfer"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender.username} => {self.receiver.username}"


class InterestLog(models.Model):
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    investments = models.ForeignKey(Investments, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Interest for {self.user.username} -- {self.amount}"


class TransactionLogs(models.Model):
    TRANSACTION_TYPE = [
        ("DEPOSIT", "Deposit"),
        ("WITHDRAWAL", "Withdrawal"),
        ("TRANSFER", "Transfer"),
        ("INVESTMENT", "Investment"),
        ("INTEREST", "Interest"),
        ("REFERRAL", "Referral"),
    ]
    STATUS_DETAIL = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("FAILED", "Failed"),
    ]
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    transaction_type = models.CharField(
        max_length=30,
        choices=TRANSACTION_TYPE,
    )
    reference_id = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=200, decimal_places=2, default=0)
    status = models.CharField(max_length=30, choices=STATUS_DETAIL, default="APPROVED")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} -- {self.transaction_type}"


class Referral(models.Model):
    referrer = models.ForeignKey(
        CustomerUser, on_delete=models.CASCADE, related_name="referrer"
    )
    referred = models.ForeignKey(
        CustomerUser, on_delete=models.CASCADE, related_name="referred_user"
    )
    bonus_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.referrer.username} referred {self.referred.username}"


class Earning(models.Model):
    user = models.ForeignKey(CustomerUser, on_delete=models.CASCADE)
    total_earning = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    last_updated = models.DateTimeField(auto_now_add=True)


# dashboard/models.py
class DashboardStat(models.Model):
    user = models.OneToOneField(CustomerUser, on_delete=models.CASCADE, default=1)
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    avaliable_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_investments = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deposits = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_withdrawals = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_referral = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_earning = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} Dashboard Stats"

    @classmethod
    def update_user_stats(cls, user):
        total_investments = (
            Investments.objects.filter(user=user, status="ACTIVE").aggregate(
                models.Sum("amount")
            )["amount__sum"]
            or 0
        )
        total_deposits = (
            Deposit.objects.filter(user=user, status="APPROVED").aggregate(
                models.Sum("amount")
            )["amount__sum"]
            or 0
        )
        total_withdrawals = (
            Withdrawal.objects.filter(user=user, status="APPROVED").aggregate(
                models.Sum("amount")
            )["amount__sum"]
            or 0
        )
        total_referral = (
            Referral.objects.filter(referrer=user).aggregate(
                models.Sum("bonus_amount")
            )["bonus_amount__sum"]
            or 0
        )
        total_earning = (
            Earning.objects.filter(user=user).aggregate(models.Sum("total_earning"))[
                "total_earning__sum"
            ]
            or 0
        )

        dashboard, created = cls.objects.get_or_create(user=user)
        dashboard.total_investments = total_investments
        dashboard.total_deposits = total_deposits
        dashboard.total_withdrawals = total_withdrawals
        dashboard.total_referral = total_referral
        dashboard.total_earning = total_earning
        balance = (total_deposits + total_earning + total_referral) - (
            total_withdrawals + total_investments
        )
        dashboard.balance = balance
        dashboard.avaliable_balance = total_investments - balance

        dashboard.save()
        return dashboard
