from django.contrib import admin
from .models import (CustomerUser, DashboardStat, Deposit, Earning, InvestmentPlan, Investments,
    Referral, TransactionLogs, Withdrawal)


# Register your models here.
@admin.register(CustomerUser)
class CustomerUserAdmin(admin.ModelAdmin):
    list_display = ("username", "email", "phone", "is_staff", "is_active")
    search_fields = ("username", "email", "phone")
    list_filter = ("is_staff", "is_active")


@admin.register(DashboardStat)
class DashboardStatAdmin(admin.ModelAdmin):
    list_display = ("user", "balance", "updated_at")
    search_fields = ("user__username", "user__email")
    list_filter = ("updated_at",)


@admin.register(Investments)
class InvestmentsAdmin(admin.ModelAdmin):
    list_display = ("user", "plan", "amount", "status")
    search_fields = ("user__username", "plan")
    list_filter = ("status", "start_date")


@admin.register(Deposit)
class DepositAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "status")
    search_fields = ("user__username",)
    list_filter = ("status", "created_at")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ("user", "amount", "status")
    search_fields = ("user__username",)
    list_filter = ("status", "created_at")


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ("referrer", "referred", "bonus_amount")
    search_fields = ("referrer__username", "referred__username")
    list_filter = ("created_at",)


@admin.register(Earning)
class EarningAdmin(admin.ModelAdmin):
    list_display = ("user", "total_earning", "last_updated")
    search_fields = ("user__username",)
    list_filter = ("last_updated",)

@admin.register(InvestmentPlan)
class InvestmentPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "roi", "min_amount", "max_amount", "duration_days")
    search_fields = ("name",)
    list_filter = ("duration_days",)

@admin.register(TransactionLogs)
class TransactionLogAdmin(admin.ModelAdmin):
    list_display = ["id", "transaction_type", "reference_id", "amount", "status", "created_at"]
    list_filter = ["id", "transaction_type", "reference_id", "status" ]