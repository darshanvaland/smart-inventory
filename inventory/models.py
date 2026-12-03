from django.conf import settings
from django.db import models


class StockTransaction(models.Model):
    class Reason(models.TextChoices):
        PURCHASE = 'purchase', 'Stock Added'
        SALE = 'sale', 'Sale'
        CANCELLATION = 'cancellation', 'Order Cancelled (restock)'
        RETURN = 'return', 'Return Received (restock)'
        ADJUSTMENT = 'adjustment', 'Manual Adjustment'

    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='stock_transactions')
    variant = models.ForeignKey(
        'products.ProductVariant', on_delete=models.CASCADE, null=True, blank=True,
        related_name='stock_transactions',
    )
    quantity_change = models.IntegerField(help_text='Positive to add stock, negative to deduct')
    reason = models.CharField(max_length=20, choices=Reason.choices)
    reference = models.CharField(max_length=100, blank=True, help_text='e.g. order number')
    note = models.CharField(max_length=255, blank=True)
    balance_after = models.IntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.product.name} {self.quantity_change:+d} ({self.reason})"
