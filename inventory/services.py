"""Stock mutation helpers - the only place that should change stock_quantity."""
from django.db import transaction

from inventory.models import StockTransaction


@transaction.atomic
def adjust_stock(product, variant=None, quantity_change=0, reason=StockTransaction.Reason.ADJUSTMENT,
                  reference='', note='', user=None):
    if quantity_change == 0:
        return None

    target = variant if variant is not None else product
    locked = type(target).objects.select_for_update().get(pk=target.pk)
    locked.stock_quantity = max(0, locked.stock_quantity + quantity_change)
    locked.save(update_fields=['stock_quantity'])

    return StockTransaction.objects.create(
        product=product,
        variant=variant,
        quantity_change=quantity_change,
        reason=reason,
        reference=reference,
        note=note,
        balance_after=locked.stock_quantity,
        created_by=user,
    )


def deduct_for_sale(product, variant, quantity, order_number, user=None):
    return adjust_stock(
        product, variant, -abs(quantity), StockTransaction.Reason.SALE,
        reference=order_number, note='Stock deducted for order', user=user,
    )


def restock_for_cancellation(product, variant, quantity, order_number, user=None):
    return adjust_stock(
        product, variant, abs(quantity), StockTransaction.Reason.CANCELLATION,
        reference=order_number, note='Restocked after cancellation', user=user,
    )


def restock_for_return(product, variant, quantity, order_number, user=None):
    return adjust_stock(
        product, variant, abs(quantity), StockTransaction.Reason.RETURN,
        reference=order_number, note='Restocked after return received', user=user,
    )
