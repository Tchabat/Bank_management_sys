import uuid
from decimal import Decimal
from django.db import models
from accounts.models import BankAccount, User


class Transaction(models.Model):
    """Enregistrement d'une opération bancaire."""

    class Type(models.TextChoices):
        DEPOT = 'DEPOT', 'Dépôt'
        RETRAIT = 'RETRAIT', 'Retrait'
        VIREMENT = 'VIREMENT', 'Virement'

    class Status(models.TextChoices):
        EN_ATTENTE = 'EN_ATTENTE', 'En attente'
        REUSSI = 'REUSSI', 'Réussi'
        ECHOUE = 'ECHOUE', 'Échoué'
        ANNULE = 'ANNULE', 'Annulé'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=20, unique=True, editable=False)
    account = models.ForeignKey(BankAccount, on_delete=models.PROTECT, related_name='transactions')
    # Pour les virements : compte destinataire
    target_account = models.ForeignKey(
        BankAccount, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='received_transactions'
    )
    transaction_type = models.CharField(max_length=10, choices=Type.choices)
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    balance_before = models.DecimalField(max_digits=15, decimal_places=2)
    balance_after = models.DecimalField(max_digits=15, decimal_places=2)
    description = models.TextField(blank=True, default='')
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.REUSSI)
    initiated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='initiated_transactions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Transaction'
        verbose_name_plural = 'Transactions'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.reference:
            import random, string
            self.reference = 'TXN' + ''.join(random.choices(string.digits, k=10))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.reference}] {self.transaction_type} {self.amount} XAF — {self.status}"
