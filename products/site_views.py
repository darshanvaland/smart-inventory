from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import Product


@ensure_csrf_cookie
def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('shop', 'category').prefetch_related('images', 'variants'),
        slug=slug, status=Product.Status.PUBLISHED, is_active=True,
    )
    related_products = (
        Product.objects.filter(category=product.category, status=Product.Status.PUBLISHED, is_active=True)
        .exclude(pk=product.pk)
        .select_related('shop', 'category')
        .prefetch_related('images')
        .order_by('-created_at')[:8]
    )
    return render(request, 'pages/product_detail.html', {
        'product': product,
        'related_products': related_products,
    })
