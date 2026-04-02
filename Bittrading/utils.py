from .models import TransactionLogs

def log_transaction(user, transaction_type, amount, reference_id, status="APPROVED"):
    """Create a new Transaction Log record"""
    TransactionLogs.objects.create(
        user=user,
        transaction_type=transaction_type,
        amount=amount,
        reference_id=reference_id,
        status=status,
    )
