from core.models import SiteSettings


def site_meta(request):
    """Expose global site/SEO settings to every template."""
    try:
        settings_obj = SiteSettings.load()
    except Exception:
        settings_obj = None
    return {'site_settings': settings_obj}


def header_counts(request):
    """Cart/wishlist badge counts for the header - never creates rows just by viewing a page."""
    from cart.models import Cart

    cart_count = 0
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
    else:
        session_key = request.session.session_key
        cart = Cart.objects.filter(session_key=session_key, user=None).first() if session_key else None
    if cart:
        cart_count = cart.total_items

    wishlist_count = 0
    if request.user.is_authenticated:
        wishlist_count = request.user.wishlist_items.count()

    return {'header_cart_count': cart_count, 'header_wishlist_count': wishlist_count}
