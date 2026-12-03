from django.contrib import admin
from unfold.admin import ModelAdmin

from inventory.models import StockTransaction


@admin.register(StockTransaction)
class StockTransactionAdmin(ModelAdmin):
    list_display = ('product', 'variant', 'quantity_change', 'reason', 'balance_after', 'reference', 'created_at')
    list_filter = ('reason', 'created_at')
    search_fields = ('product__name', 'reference', 'note')
    autocomplete_fields = ('product', 'variant')
    readonly_fields = ('created_at',)

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
