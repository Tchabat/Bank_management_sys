from decimal import Decimal
from rest_framework import serializers
from .models import Transaction
from accounts.models import BankAccount
from accounts.serializers import BankAccountSerializer


class TransactionSerializer(serializers.ModelSerializer):
    """Lecture d'une transaction."""
    transaction_type_label = serializers.CharField(source='get_transaction_type_display', read_only=True)
    status_label = serializers.CharField(source='get_status_display', read_only=True)
    account_number = serializers.CharField(source='account.account_number', read_only=True)
    target_account_number = serializers.CharField(source='target_account.account_number', read_only=True, default=None)

    class Meta:
        model = Transaction
        fields = [
            'id', 'reference', 'account_number', 'target_account_number',
            'transaction_type', 'transaction_type_label',
            'amount', 'balance_before', 'balance_after',
            'description', 'status', 'status_label', 'created_at'
        ]
        read_only_fields = fields


# ─── Dépôt ───────────────────────────────────────────────────────────────────

class DepotSerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal('100'))
    description = serializers.CharField(max_length=255, required=False, default='Dépôt')

    def validate_account_id(self, value):
        user = self.context['request'].user
        try:
            account = BankAccount.objects.get(id=value)
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError('Compte introuvable.')
        if not user.is_admin_user and account.user != user:
            raise serializers.ValidationError('Ce compte ne vous appartient pas.')
        if account.status != BankAccount.Status.ACTIF:
            raise serializers.ValidationError('Ce compte est suspendu ou fermé.')
        self._account = account
        return value

    def save(self):
        from django.db import transaction as db_transaction
        with db_transaction.atomic():
            account = BankAccount.objects.select_for_update().get(id=self._account.id)
            amount = self.validated_data['amount']
            balance_before = account.balance
            account.balance = account.balance + amount
            account.save()
            return Transaction.objects.create(
                account=account,
                transaction_type=Transaction.Type.DEPOT,
                amount=amount,
                balance_before=balance_before,
                balance_after=account.balance,
                description=self.validated_data.get('description', 'Dépôt'),
                status=Transaction.Status.REUSSI,
                initiated_by=self.context['request'].user,
            )


# ─── Retrait ──────────────────────────────────────────────────────────────────

class RetraitSerializer(serializers.Serializer):
    account_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal('100'))
    description = serializers.CharField(max_length=255, required=False, default='Retrait')

    def validate_account_id(self, value):
        user = self.context['request'].user
        try:
            account = BankAccount.objects.get(id=value)
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError('Compte introuvable.')
        if not user.is_admin_user and account.user != user:
            raise serializers.ValidationError('Ce compte ne vous appartient pas.')
        if account.status != BankAccount.Status.ACTIF:
            raise serializers.ValidationError('Ce compte est suspendu ou fermé.')
        self._account = account
        return value

    def validate(self, attrs):
        account = self._account
        if account.balance < attrs['amount']:
            raise serializers.ValidationError({
                'amount': f'Solde insuffisant. Solde disponible: {account.balance} XAF.'
            })
        return attrs

    def save(self):
        from django.db import transaction as db_transaction
        with db_transaction.atomic():
            account = BankAccount.objects.select_for_update().get(id=self._account.id)
            amount = self.validated_data['amount']
            # Re-check balance inside the lock
            if account.balance < amount:
                raise serializers.ValidationError({'amount': f'Solde insuffisant. Solde disponible: {account.balance} XAF.'})
            balance_before = account.balance
            account.balance = account.balance - amount
            account.save()
            return Transaction.objects.create(
                account=account,
                transaction_type=Transaction.Type.RETRAIT,
                amount=amount,
                balance_before=balance_before,
                balance_after=account.balance,
                description=self.validated_data.get('description', 'Retrait'),
                status=Transaction.Status.REUSSI,
                initiated_by=self.context['request'].user,
            )


# ─── Virement ────────────────────────────────────────────────────────────────

class VirementSerializer(serializers.Serializer):
    source_account_id = serializers.UUIDField()
    target_account_number = serializers.CharField(max_length=20)
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal('100'))
    description = serializers.CharField(max_length=255, required=False, default='Virement')

    def validate_source_account_id(self, value):
        user = self.context['request'].user
        try:
            account = BankAccount.objects.get(id=value)
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError('Compte source introuvable.')
        if not user.is_admin_user and account.user != user:
            raise serializers.ValidationError('Ce compte ne vous appartient pas.')
        if account.status != BankAccount.Status.ACTIF:
            raise serializers.ValidationError('Compte source suspendu ou fermé.')
        self._source = account
        return value

    def validate_target_account_number(self, value):
        try:
            account = BankAccount.objects.get(account_number=value, status=BankAccount.Status.ACTIF)
        except BankAccount.DoesNotExist:
            raise serializers.ValidationError('Compte destinataire introuvable ou inactif.')
        self._target = account
        return value

    def validate(self, attrs):
        if hasattr(self, '_source') and hasattr(self, '_target'):
            if self._source == self._target:
                raise serializers.ValidationError('Source et destinataire identiques.')
            if self._source.balance < attrs['amount']:
                raise serializers.ValidationError({
                    'amount': f'Solde insuffisant. Disponible: {self._source.balance} XAF.'
                })
        return attrs

    def save(self):
        from django.db import transaction as db_transaction
        amount = self.validated_data['amount']

        with db_transaction.atomic():
            source = BankAccount.objects.select_for_update().get(id=self._source.id)
            target = BankAccount.objects.select_for_update().get(id=self._target.id)

            if source == target:
                raise serializers.ValidationError('Source et destinataire identiques.')
            if source.balance < amount:
                raise serializers.ValidationError({'amount': f'Solde insuffisant. Disponible: {source.balance} XAF.'})

            src_balance_before = source.balance
            source.balance = source.balance - amount
            source.save()

            tgt_balance_before = target.balance
            target.balance = target.balance + amount
            target.save()

            txn = Transaction.objects.create(
                account=source,
                target_account=target,
                transaction_type=Transaction.Type.VIREMENT,
                amount=amount,
                balance_before=src_balance_before,
                balance_after=source.balance,
                description=self.validated_data.get('description', 'Virement'),
                status=Transaction.Status.REUSSI,
                initiated_by=self.context['request'].user,
            )
        return txn