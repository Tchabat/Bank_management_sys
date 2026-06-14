from django.shortcuts import render

from rest_framework import generics, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.db.models import Q, Sum

from .models import Transaction
from accounts.models import BankAccount
from accounts.permissions import IsAdminUser
from .serializers import (
    TransactionSerializer, DepotSerializer,
    RetraitSerializer, VirementSerializer
)


# ══════════════════════════════════════════════════════════════════════════════
# OPÉRATIONS BANCAIRES — Client
# ══════════════════════════════════════════════════════════════════════════════

class DepotView(generics.CreateAPIView):
    """
    POST /api/transactions/depot/
    Effectuer un dépôt sur un compte.

    Body:
        account_id  : UUID du compte
        amount      : Montant (min 100 XAF)
        description : (optionnel)
    """
    serializer_class = DepotSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = serializer.save()
        return Response(
            {
                'message': 'Dépôt effectué avec succès.',
                'transaction': TransactionSerializer(transaction).data
            },
            status=status.HTTP_201_CREATED
        )


class RetraitView(generics.CreateAPIView):
    """
    POST /api/transactions/retrait/
    Effectuer un retrait depuis un compte.

    Body:
        account_id  : UUID du compte
        amount      : Montant (min 100 XAF)
        description : (optionnel)
    """
    serializer_class = RetraitSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = serializer.save()
        return Response(
            {
                'message': 'Retrait effectué avec succès.',
                'transaction': TransactionSerializer(transaction).data
            },
            status=status.HTTP_201_CREATED
        )


class VirementView(generics.CreateAPIView):
    """
    POST /api/transactions/virement/
    Effectuer un virement vers un autre compte.

    Body:
        source_account_id       : UUID du compte source
        target_account_number   : Numéro du compte destinataire
        amount                  : Montant (min 100 XAF)
        description             : (optionnel)
    """
    serializer_class = VirementSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transaction = serializer.save()
        return Response(
            {
                'message': 'Virement effectué avec succès.',
                'transaction': TransactionSerializer(transaction).data
            },
            status=status.HTTP_201_CREATED
        )


class MyTransactionsView(generics.ListAPIView):
    """
    GET /api/transactions/
    Historique de toutes mes transactions (tous mes comptes).

    Query params:
        account_id      : filtrer par compte
        type            : DEPOT | RETRAIT | VIREMENT
        status          : REUSSI | ECHOUE | EN_ATTENTE
    """
    serializer_class = TransactionSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_queryset(self):
        # TEMP: retourner toutes les transactions pour tests
        qs = Transaction.objects.all().select_related('account', 'target_account')

        account_id = self.request.query_params.get('account_id')
        txn_type = self.request.query_params.get('type')
        txn_status = self.request.query_params.get('status')

        if account_id:
            qs = qs.filter(account__id=account_id)
        if txn_type:
            qs = qs.filter(transaction_type=txn_type.upper())
        if txn_status:
            qs = qs.filter(status=txn_status.upper())
        return qs


class AccountTransactionsView(generics.ListAPIView):
    """
    GET /api/transactions/account/{account_id}/
    Historique des transactions d'un compte précis.
    """
    serializer_class = TransactionSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger

    def get_queryset(self):
        # TEMP: retourner toutes les transactions pour tests
        account_id = self.kwargs['account_id']
        return Transaction.objects.filter(account=account_id).select_related('account', 'target_account')


# ══════════════════════════════════════════════════════════════════════════════
# ADMIN — Vue globale des transactions
# ══════════════════════════════════════════════════════════════════════════════

class AdminTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /api/admin/transactions/           → toutes les transactions
    GET /api/admin/transactions/{id}/      → détail d'une transaction
    GET /api/admin/transactions/stats/     → statistiques globales
    """
    serializer_class = TransactionSerializer
    permission_classes = [AllowAny]  # TEMP: pour tests Swagger (IsAdminUser en production)

    def get_queryset(self):
        qs = Transaction.objects.select_related('account', 'account__user', 'target_account').all()
        txn_type = self.request.query_params.get('type')
        txn_status = self.request.query_params.get('status')
        user_id = self.request.query_params.get('user_id')

        if txn_type:
            qs = qs.filter(transaction_type=txn_type.upper())
        if txn_status:
            qs = qs.filter(status=txn_status.upper())
        if user_id:
            qs = qs.filter(account__user__id=user_id)
        return qs

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Statistiques globales des transactions."""
        qs = Transaction.objects.filter(status=Transaction.Status.REUSSI)
        data = {
            'total_transactions': qs.count(),
            'total_depots': qs.filter(transaction_type=Transaction.Type.DEPOT).count(),
            'total_retraits': qs.filter(transaction_type=Transaction.Type.RETRAIT).count(),
            'total_virements': qs.filter(transaction_type=Transaction.Type.VIREMENT).count(),
            'montant_total_depots': qs.filter(transaction_type=Transaction.Type.DEPOT).aggregate(
                total=Sum('amount'))['total'] or 0,
            'montant_total_retraits': qs.filter(transaction_type=Transaction.Type.RETRAIT).aggregate(
                total=Sum('amount'))['total'] or 0,
            'total_comptes': BankAccount.objects.count(),
            'comptes_actifs': BankAccount.objects.filter(status=BankAccount.Status.ACTIF).count(),
        }
        return Response(data)