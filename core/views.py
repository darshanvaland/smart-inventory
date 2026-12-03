from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import ensure_csrf_cookie

from products.models import Category, Product
from vendors.models import Shop

SORT_OPTIONS = {
    'newest': '-created_at',
    'price_asc': 'price',
    'price_desc': '-price',
    'rating': '-rating_avg',
}


@ensure_csrf_cookie
def home(request):
    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    shop_slug = request.GET.get('shop', '').strip()

    all_categories_qs = Category.objects.filter(is_active=True, parent__isnull=True).order_by('display_order', 'name')
    categories = all_categories_qs[:10]

    base_qs = (
        Product.objects.filter(status=Product.Status.PUBLISHED, is_active=True)
        .select_related('shop', 'category')
        .prefetch_related('images')
    )

    selected_category = None
    if category_slug:
        selected_category = all_categories_qs.filter(slug=category_slug).first() or Category.objects.filter(slug=category_slug, is_active=True).first()
        if selected_category:
            base_qs = base_qs.filter(category=selected_category)

    selected_shop = None
    if shop_slug:
        selected_shop = Shop.objects.filter(slug=shop_slug, status=Shop.Status.APPROVED, is_active=True).first()
        if selected_shop:
            base_qs = base_qs.filter(shop=selected_shop)

    if query:
        base_qs = base_qs.filter(Q(name__icontains=query) | Q(description__icontains=query) | Q(short_description__icontains=query))

    context = {
        'categories': categories,
        'search_query': query,
        'selected_category': selected_category,
        'selected_shop': selected_shop,
        'free_shipping_threshold': settings.FREE_SHIPPING_THRESHOLD,
    }

    if query or selected_category or selected_shop:
        min_price = request.GET.get('min_price', '').strip()
        max_price = request.GET.get('max_price', '').strip()
        min_rating = request.GET.get('min_rating', '').strip()
        in_stock = request.GET.get('in_stock') == '1'
        sort = request.GET.get('sort', 'newest')
        if sort not in SORT_OPTIONS:
            sort = 'newest'

        if min_price.isdigit():
            base_qs = base_qs.filter(price__gte=int(min_price))
        if max_price.isdigit():
            base_qs = base_qs.filter(price__lte=int(max_price))
        if min_rating.isdigit():
            base_qs = base_qs.filter(rating_avg__gte=int(min_rating))
        if in_stock:
            base_qs = base_qs.filter(stock_quantity__gt=0)

        base_qs = base_qs.order_by(SORT_OPTIONS[sort])
        paginator = Paginator(base_qs, 12)
        page_obj = paginator.get_page(request.GET.get('page'))

        context.update({
            'search_results': page_obj.object_list,
            'page_obj': page_obj,
            'sort': sort,
            'min_price': min_price,
            'max_price': max_price,
            'min_rating': min_rating,
            'in_stock': in_stock,
        })
    else:
        context['hero_products'] = list(
            base_qs.filter(is_featured=True).exclude(images=None).order_by('-rating_avg')[:3],
        )
        context['featured_products'] = base_qs.filter(is_featured=True).order_by('-created_at')[:8]
        context['latest_products'] = base_qs.order_by('-created_at')[:12]
        context['top_rated_products'] = base_qs.filter(rating_count__gt=0).order_by('-rating_avg', '-rating_count')[:10]

        deal_candidates = list(base_qs.filter(compare_at_price__gt=F('price')).order_by('-created_at')[:60])
        context['flash_deals'] = sorted(deal_candidates, key=lambda p: p.discount_percent, reverse=True)[:8]

        context['featured_shops'] = (
            Shop.objects.filter(status=Shop.Status.APPROVED, is_active=True)
            .annotate(live_product_count=Count(
                'products', filter=Q(products__status=Product.Status.PUBLISHED, products__is_active=True),
            ))
            .order_by('-live_product_count')[:6]
        )

        context['stats'] = {
            'sellers': Shop.objects.filter(status=Shop.Status.APPROVED, is_active=True).count(),
            'products': Product.objects.filter(status=Product.Status.PUBLISHED, is_active=True).count(),
            'categories': Category.objects.filter(is_active=True).count(),
        }

    return render(request, 'pages/home.html', context)


def robots_txt(request):
    lines = [
        'User-Agent: *',
        'Allow: /',
        'Disallow: /admin/',
        'Disallow: /api/',
        'Disallow: /api-auth/',
        'Disallow: /accounts/',
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse('\n'.join(lines), content_type='text/plain')
