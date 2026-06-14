from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    DepotView, RetraitView, VirementView,
    MyTransactionsView, AccountTransactionsView,
    AdminTransactionViewSet
)

router = DefaultRouter()
router.register(r'admin/transactions', AdminTransactionViewSet, basename='admin-transactions')

urlpatterns = [
    # ── Opérations ────────────────────────────────────────────────────────────
    path('transactions/depot/', DepotView.as_view(), name='depot'),
    path('transactions/retrait/', RetraitView.as_view(), name='retrait'),
    path('transactions/virement/', VirementView.as_view(), name='virement'),

    # ── Historique ────────────────────────────────────────────────────────────
    path('transactions/', MyTransactionsView.as_view(), name='my-transactions'),
    path('transactions/account/<uuid:account_id>/', AccountTransactionsView.as_view(), name='account-transactions'),

    # ── Admin router ──────────────────────────────────────────────────────────
    path('', include(router.urls)),
]