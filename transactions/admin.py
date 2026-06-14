from django.contrib import admin
from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['reference', 'account', 'transaction_type', 'amount', 'status', 'created_at']
    list_filter = ['transaction_type', 'status']
    search_fields = ['reference', 'account__account_number', 'account__user__email']
    readonly_fields = ['reference', 'balance_before', 'balance_after', 'created_at']
    ordering = ['-created_at']