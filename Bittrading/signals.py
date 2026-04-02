from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Deposit, Withdrawal, DashboardStat,Earning,Investments,Referral, TransactionLogs
from django.db import models

@receiver(post_save, sender=Deposit)
def update_deposit_stat(sender, instance, **kwargs):
    if instance.status == "APPROVED":
        stat, created = DashboardStat.objects.get_or_create(user=instance.user)
        total_deposits = Deposit.objects.filter(user=instance.user, status="APPROVED").aggregate(models.Sum("amount"))["amount__sum"] or 0
        stat.total_deposits = total_deposits
        stat.balance = total_deposits - stat.total_withdrawals
        stat.save()

@receiver(post_save, sender=Withdrawal)
def update_withdrawal_stat(sender, instance, **kwargs):
    if instance.status == "APPROVED":
        stat, created = DashboardStat.objects.get_or_create(user=instance.user)
        total_withdrawals = Withdrawal.objects.filter(user=instance.user, status="APPROVED").aggregate(models.Sum("amount"))["amount__sum"] or 0
        stat.total_withdrawals = total_withdrawals
        stat.balance = stat.total_deposits - total_withdrawals
        stat.save()
        
@receiver(post_save, sender=Deposit)
@receiver(post_save, sender=Withdrawal)
@receiver(post_save, sender=Earning)
@receiver(post_save, sender=Investments)
@receiver(post_save, sender=Referral)
def update_dashboard_stats(sender, instance, **kwargs):
    """
    Whenever a Deposit, Withdrawal, Earning, Investment, or Referral is saved,
    automatically recalculate the user's dashboard stats.
    """
    user = getattr(instance, "user", None) or getattr(instance, "referrer", None)
    if user:
        DashboardStat.update_user_stats(user)

@receiver(post_save, sender=Withdrawal)
def update_withdrawal_log(sender, instance, **kwargs):
    TransactionLogs.objects.filter(reference_id=instance.reference_id).update(status=instance.status)
