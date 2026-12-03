from django.db import transaction

from cart.models import Cart, CartItem


def get_or_create_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    if not request.session.session_key:
        request.session.create()
    session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


@transaction.atomic
def merge_session_cart_into_user(request, user):
    """Called right after login - folds the anonymous session cart into the user's cart."""
    if not request.session.session_key:
        return
    try:
        session_cart = Cart.objects.get(session_key=request.session.session_key, user=None)
    except Cart.DoesNotExist:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    for item in session_cart.items.all():
        existing = user_cart.items.filter(product=item.product, variant=item.variant).first()
        if existing:
            existing.quantity += item.quantity
            existing.save(update_fields=['quantity'])
        else:
            item.cart = user_cart
            item.save(update_fields=['cart'])
    session_cart.delete()


def add_item(cart, product, variant=None, quantity=1):
    item, created = CartItem.objects.get_or_create(
        cart=cart, product=product, variant=variant, defaults={'quantity': quantity},
    )
    if not created:
        item.quantity += quantity
        item.save(update_fields=['quantity'])
    return item


def set_quantity(cart, item_id, quantity):
    item = cart.items.get(pk=item_id)
    if quantity <= 0:
        item.delete()
        return None
    item.quantity = quantity
    item.save(update_fields=['quantity'])
    return item


def remove_item(cart, item_id):
    cart.items.filter(pk=item_id).delete()


def clear_cart(cart):
    cart.items.all().delete()
