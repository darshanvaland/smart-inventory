from django.core.exceptions import ValidationError
from django.db import transaction

from accounts.models import User
from vendors.models import Shop


@transaction.atomic
def register_shop(user, **shop_data):
    if hasattr(user, 'shop'):
        raise ValidationError('You already have a shop registered on this account.')

    shop = Shop.objects.create(owner=user, **shop_data)
    if user.role != User.Role.VENDOR:
        user.role = User.Role.VENDOR
        user.save(update_fields=['role'])
    return shop


def approve_shop(shop, reviewed_by=None):
    shop.approve()
    return shop


def reject_shop(shop, reason='', reviewed_by=None):
    shop.reject(reason=reason)
    return shop


def suspend_shop(shop):
    shop.suspend()
    return shop
