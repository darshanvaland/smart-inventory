import io
import random
from decimal import Decimal

import requests
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from accounts.models import User
from products.models import Category, Product, ProductImage
from vendors.models import Shop

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    Image = None


FONT_PATHS = [
    'C:/Windows/Fonts/segoeuib.ttf',
    'C:/Windows/Fonts/arialbd.ttf',
    'C:/Windows/Fonts/arial.ttf',
]

PICSUM_SOURCE = 'https://picsum.photos/seed/{seed}/{size}'
OPENVERSE_SEARCH_URL = 'https://api.openverse.org/v1/images/'
USER_AGENT = 'Mozilla/5.0 (compatible; SmartInventorySeedBot/1.0)'


def _load_font(size):
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def make_placeholder_image(label, start_hex, end_hex, size=700):
    """Generates a clean gradient + bold-initials placeholder photo (last-resort fallback)."""
    start = tuple(int(start_hex[i:i + 2], 16) for i in (0, 2, 4))
    end = tuple(int(end_hex[i:i + 2], 16) for i in (0, 2, 4))
    img = Image.new('RGB', (size, size), start)
    draw = ImageDraw.Draw(img)
    for y in range(size):
        t = y / size
        row = tuple(int(start[i] + (end[i] - start[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=row)

    overlay = Image.new('RGBA', (size, size), (255, 255, 255, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.polygon([(0, 0), (size * 0.65, 0), (size * 0.3, size), (0, size)], fill=(255, 255, 255, 18))
    img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')
    draw = ImageDraw.Draw(img)

    font = _load_font(int(size * 0.3))
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1]), label, font=font, fill=(255, 255, 255, 235))
    return img


def _crop_square(img, size):
    w, h = img.size
    side = min(w, h)
    left, top = (w - side) // 2, (h - side) // 2
    return img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)


PREFERRED_SOURCES = ['stocksnap', 'rawpixel', 'flickr']
MIN_PHOTO_DIMENSION = 400


def _search_openverse(keyword, timeout, use_photo_category=True):
    params = {'q': keyword, 'page_size': 20, 'license_type': 'commercial', 'mature': 'false'}
    if use_photo_category:
        params['category'] = 'photograph'
    try:
        search = requests.get(
            OPENVERSE_SEARCH_URL, params=params, headers={'User-Agent': USER_AGENT}, timeout=timeout,
        )
        search.raise_for_status()
        return search.json().get('results', [])
    except (requests.RequestException, ValueError):
        return []


def _download_openverse_image(keyword, size, timeout=8):
    """Searches Openverse (keyless, CC-licensed real photo search) for the keyword,
    restricted to actual photographs (not diagrams/illustrations/scans), prefers
    proper stock-photo sources, and returns a square-cropped PIL Image, or None."""
    results = _search_openverse(keyword, timeout, use_photo_category=True)
    if not results:
        results = _search_openverse(keyword, timeout, use_photo_category=False)
    if not results:
        return None

    def source_rank(result):
        # live.staticflickr.com frequently 403s on hotlinked downloads, so try it last.
        source = result.get('source', '')
        if source in ('stocksnap', 'rawpixel'):
            return 0
        if source == 'flickr':
            return 2
        return 1

    results.sort(key=source_rank)
    candidates = results[:10]
    random.shuffle(candidates)

    for result in candidates:
        image_url = result.get('url')
        if not image_url:
            continue
        width, height = result.get('width') or 0, result.get('height') or 0
        if width and height and min(width, height) < MIN_PHOTO_DIMENSION:
            continue
        try:
            photo = requests.get(image_url, timeout=timeout, headers={'User-Agent': USER_AGENT})
            photo.raise_for_status()
            if 'image' not in photo.headers.get('Content-Type', ''):
                continue
            img = Image.open(io.BytesIO(photo.content)).convert('RGB')
            return _crop_square(img, size)
        except Exception:
            continue
    return None


def _download_picsum_image(seed, size, timeout=6):
    """Deterministic real stock photo fallback when Openverse has no usable match."""
    try:
        resp = requests.get(PICSUM_SOURCE.format(seed=seed, size=size), timeout=timeout)
        resp.raise_for_status()
        if 'image' not in resp.headers.get('Content-Type', ''):
            return None
        return Image.open(io.BytesIO(resp.content)).convert('RGB')
    except Exception:
        return None


def _image_to_content_file(img, quality=88):
    buffer = io.BytesIO()
    img.save(buffer, format='JPEG', quality=quality)
    return ContentFile(buffer.getvalue())


def get_product_photo(keyword, slug, color_start, color_end, size=700):
    """Real photo matching the product's keyword > deterministic real stock photo > generated gradient."""
    img = _download_openverse_image(keyword, size)
    if img is not None:
        return _image_to_content_file(img), 'openverse'
    img = _download_picsum_image(slug, size)
    if img is not None:
        return _image_to_content_file(img), 'picsum'
    return _image_to_content_file(make_placeholder_image(keyword[:2].upper(), color_start, color_end, size)), 'placeholder'


def make_category_collage(keywords, label, start_hex, end_hex, tile_size=300):
    """Builds one category thumbnail from 2-3 real photos (one per keyword) placed
    side by side, e.g. Electronics -> [smartphone, laptop, headphones] in one image."""
    tiles = [_download_openverse_image(kw, tile_size) for kw in keywords]

    if not any(tiles):
        return _image_to_content_file(make_placeholder_image(label, start_hex, end_hex, size=tile_size * len(keywords)))

    canvas = Image.new('RGB', (tile_size * len(tiles), tile_size), (255, 255, 255))
    for i, tile in enumerate(tiles):
        if tile is None:
            tile = make_placeholder_image(label, start_hex, end_hex, size=tile_size)
        canvas.paste(tile, (i * tile_size, 0))

    draw = ImageDraw.Draw(canvas)
    for i in range(1, len(tiles)):
        x = i * tile_size
        draw.rectangle([x - 2, 0, x + 2, tile_size], fill=(255, 255, 255))

    return _image_to_content_file(canvas)


CATEGORY_DATA = [
    {'name': 'Electronics', 'colors': ('1e3a8a', '2563eb'), 'label': 'EL', 'keywords': ['smartphone', 'laptop computer', 'wireless headphones']},
    {'name': 'Fashion & Apparel', 'colors': ('9d174d', 'ec4899'), 'label': 'FA', 'keywords': ['fashion clothing rack', 'running sneakers', 'leather handbag']},
    {'name': 'Home & Kitchen', 'colors': ('14532d', '22c55e'), 'label': 'HK', 'keywords': ['stainless steel cookware', 'electric kettle', 'sofa couch']},
    {'name': 'Beauty & Personal Care', 'colors': ('6b21a8', 'c026d3'), 'label': 'BP', 'keywords': ['makeup cosmetics', 'skincare bottles', 'perfume bottle']},
    {'name': 'Sports & Fitness', 'colors': ('9a3412', 'f97316'), 'label': 'SF', 'keywords': ['yoga mat', 'dumbbell weights', 'running shoes']},
    {'name': 'Books & Stationery', 'colors': ('78350f', 'd97706'), 'label': 'BS', 'keywords': ['stack of books', 'notebook and pen', 'stationery desk']},
    {'name': 'Toys & Games', 'colors': ('155e75', '06b6d4'), 'label': 'TG', 'keywords': ['kids toys', 'building blocks toy', 'remote control car']},
    {'name': 'Groceries & Essentials', 'colors': ('3f6212', '84cc16'), 'label': 'GE', 'keywords': ['fresh grocery vegetables', 'olive oil bottle', 'dry fruits nuts']},
]

CATEGORY_HIGHLIGHTS = {
    'Electronics': ['1-year manufacturer warranty', 'Fast charging & long battery life', 'Premium build quality', 'Certified for safety compliance'],
    'Fashion & Apparel': ['Breathable, skin-friendly fabric', 'True-to-size comfortable fit', 'Easy machine wash care', 'Fade-resistant colours'],
    'Home & Kitchen': ['Durable, food-safe materials', 'Easy to clean surfaces', '1-year warranty on parts', 'Energy-efficient design'],
    'Beauty & Personal Care': ['Dermatologically tested formula', 'No harmful chemicals or parabens', 'Suitable for daily use', 'Cruelty-free'],
    'Sports & Fitness': ['Built for daily training use', 'Sweat and slip resistant', 'Compact & travel friendly', 'Beginner to advanced friendly'],
    'Books & Stationery': ['Premium paper quality', 'Compact and portable', 'Great gifting option', 'Smudge-free writing experience'],
    'Toys & Games': ['Non-toxic, child-safe materials', 'Boosts creativity & motor skills', 'Age-appropriate design', 'Easy for parents to supervise'],
    'Groceries & Essentials': ['Sourced from trusted farms', 'No preservatives added', 'Freshness-sealed packaging', 'Lab-tested for purity'],
}

SHOP_DATA = [
    {'name': 'Urban Trends', 'city': 'Mumbai', 'state': 'Maharashtra'},
    {'name': 'GadgetHub Official', 'city': 'Bengaluru', 'state': 'Karnataka'},
    {'name': 'HomeEase Living', 'city': 'Delhi', 'state': 'Delhi'},
]

PRODUCTS_BY_CATEGORY = {
    'Electronics': [
        {'name': 'Wireless Noise-Cancelling Headphones', 'price': 3499, 'compare_at': 5999, 'featured': True, 'keyword': 'wireless headphones'},
        {'name': '65W Fast Charging Power Bank 20000mAh', 'price': 1299, 'compare_at': 1999, 'featured': False, 'keyword': 'power bank charger'},
        {'name': 'Smart Fitness Watch with AMOLED Display', 'price': 2799, 'compare_at': 4499, 'featured': True, 'keyword': 'smart watch'},
        {'name': 'Portable Bluetooth Speaker - Deep Bass', 'price': 1599, 'compare_at': 2499, 'featured': False, 'keyword': 'bluetooth speaker'},
        {'name': 'Mechanical Gaming Keyboard RGB', 'price': 2199, 'compare_at': 3499, 'featured': False, 'keyword': 'gaming keyboard'},
        {'name': '4K Action Camera with Waterproof Case', 'price': 4999, 'compare_at': 7999, 'featured': True, 'keyword': 'action camera'},
    ],
    'Fashion & Apparel': [
        {'name': "Men's Slim Fit Casual Shirt", 'price': 799, 'compare_at': 1499, 'featured': True, 'keyword': 'men casual shirt'},
        {'name': "Women's Floral Summer Dress", 'price': 1199, 'compare_at': 2199, 'featured': False, 'keyword': 'summer dress'},
        {'name': 'Unisex Running Sneakers', 'price': 1999, 'compare_at': 3499, 'featured': True, 'keyword': 'running sneakers'},
        {'name': 'Leather Crossbody Sling Bag', 'price': 1099, 'compare_at': 1799, 'featured': False, 'keyword': 'leather sling bag'},
        {'name': "Women's High-Waist Denim Jeans", 'price': 1399, 'compare_at': 2399, 'featured': False, 'keyword': 'denim jeans'},
        {'name': "Men's Leather Analog Watch", 'price': 1799, 'compare_at': 2999, 'featured': True, 'keyword': 'mens watch'},
    ],
    'Home & Kitchen': [
        {'name': 'Stainless Steel Air-Fryer 5L', 'price': 3299, 'compare_at': 4999, 'featured': True, 'keyword': 'air fryer'},
        {'name': 'Non-Stick Cookware Set (5 Pcs)', 'price': 1899, 'compare_at': 2999, 'featured': False, 'keyword': 'cookware set'},
        {'name': 'Memory Foam Pillow (Set of 2)', 'price': 899, 'compare_at': 1399, 'featured': False, 'keyword': 'memory foam pillow'},
        {'name': 'Electric Kettle 1.5L Stainless Steel', 'price': 999, 'compare_at': 1599, 'featured': False, 'keyword': 'electric kettle'},
        {'name': 'Scented Soy Candle Gift Set', 'price': 699, 'compare_at': 1099, 'featured': True, 'keyword': 'scented candles'},
    ],
    'Beauty & Personal Care': [
        {'name': 'Vitamin C Glow Serum 30ml', 'price': 499, 'compare_at': 899, 'featured': True, 'keyword': 'face serum skincare'},
        {'name': 'Professional Hair Dryer 2200W', 'price': 1399, 'compare_at': 2299, 'featured': False, 'keyword': 'hair dryer'},
        {'name': 'Matte Lipstick Combo Set (3 Pcs)', 'price': 599, 'compare_at': 999, 'featured': False, 'keyword': 'lipstick makeup'},
        {'name': 'Electric Trimmer for Men', 'price': 899, 'compare_at': 1499, 'featured': True, 'keyword': 'trimmer grooming'},
    ],
    'Sports & Fitness': [
        {'name': 'Yoga Mat with Carry Strap - 6mm', 'price': 599, 'compare_at': 999, 'featured': False, 'keyword': 'yoga mat'},
        {'name': 'Adjustable Dumbbell Set 20kg', 'price': 2499, 'compare_at': 3999, 'featured': True, 'keyword': 'dumbbell weights'},
        {'name': 'Resistance Bands Set (5 Levels)', 'price': 449, 'compare_at': 799, 'featured': False, 'keyword': 'resistance bands'},
        {'name': 'Insulated Sports Water Bottle 1L', 'price': 399, 'compare_at': 699, 'featured': False, 'keyword': 'water bottle sports'},
    ],
    'Books & Stationery': [
        {'name': 'The Art of Clear Thinking - Bestseller', 'price': 349, 'compare_at': 599, 'featured': False, 'keyword': 'open book reading'},
        {'name': 'A5 Hardcover Ruled Notebook (Pack of 3)', 'price': 299, 'compare_at': 499, 'featured': False, 'keyword': 'notebook stationery'},
        {'name': 'Daily Planner & Productivity Journal', 'price': 449, 'compare_at': 799, 'featured': True, 'keyword': 'planner journal'},
        {'name': 'Premium Gel Pens Set (10 Pcs)', 'price': 249, 'compare_at': 399, 'featured': False, 'keyword': 'gel pens'},
    ],
    'Toys & Games': [
        {'name': 'Building Blocks STEM Learning Kit', 'price': 899, 'compare_at': 1499, 'featured': True, 'keyword': 'building blocks toy'},
        {'name': 'Remote Control Stunt Car', 'price': 1299, 'compare_at': 2199, 'featured': False, 'keyword': 'remote control car toy'},
        {'name': 'Wooden Puzzle Brain Teaser Set', 'price': 499, 'compare_at': 899, 'featured': False, 'keyword': 'wooden puzzle toy'},
        {'name': 'Kids Board Game - Family Edition', 'price': 799, 'compare_at': 1299, 'featured': True, 'keyword': 'board game'},
    ],
    'Groceries & Essentials': [
        {'name': 'Cold-Pressed Extra Virgin Olive Oil 1L', 'price': 649, 'compare_at': 899, 'featured': False, 'keyword': 'olive oil bottle'},
        {'name': 'Premium Assorted Dry Fruits 500g', 'price': 799, 'compare_at': 1199, 'featured': True, 'keyword': 'dry fruits nuts'},
        {'name': 'Organic Honey 500g', 'price': 399, 'compare_at': 599, 'featured': False, 'keyword': 'honey jar'},
        {'name': 'Herbal Green Tea Bags (100 Count)', 'price': 349, 'compare_at': 549, 'featured': False, 'keyword': 'green tea'},
    ],
}


class Command(BaseCommand):
    help = 'Seeds demo categories, vendor shops, and products with real, keyword-relevant photos.'

    def add_arguments(self, parser):
        parser.add_argument('--reset-images', action='store_true', help='Re-download/regenerate images even if products already exist.')

    def handle(self, *args, **options):
        if Image is None:
            self.stderr.write(self.style.ERROR('Pillow is required to generate placeholder images.'))
            return

        reset_images = options.get('reset_images', False)

        shops = self._seed_shops()
        categories = self._seed_categories(reset_images)
        self._seed_products(categories, shops, reset_images)

        self.stdout.write(self.style.SUCCESS(
            f'Seeded {Category.objects.count()} categories, {Shop.objects.count()} shops, '
            f'{Product.objects.count()} products.',
        ))

    def _seed_shops(self):
        shops = []
        for data in SHOP_DATA:
            username = slugify(data['name']).replace('-', '_') + '_seller'
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': f'{username}@example.com',
                    'first_name': data['name'].split()[0],
                    'role': User.Role.VENDOR,
                    'is_active': True,
                },
            )
            if created:
                user.set_unusable_password()
                user.save(update_fields=['password'])

            shop, _ = Shop.objects.get_or_create(
                owner=user,
                defaults={
                    'name': data['name'],
                    'description': f"{data['name']} is a trusted seller on our marketplace, "
                                    f"offering quality products with fast dispatch from {data['city']}.",
                    'support_email': f'support@{slugify(data["name"])}.example.com',
                    'support_phone': '9876543210',
                    'city': data['city'],
                    'state': data['state'],
                    'status': Shop.Status.APPROVED,
                    'is_active': True,
                },
            )
            shops.append(shop)
        return shops

    def _seed_categories(self, reset_images=False):
        categories = {}
        for i, data in enumerate(CATEGORY_DATA):
            category, created = Category.objects.get_or_create(
                name=data['name'],
                defaults={'display_order': i, 'is_active': True},
            )
            if created or not category.image or reset_images:
                slug = slugify(data['name'])
                start, end = data['colors']
                image_file = make_category_collage(data['keywords'], data['label'], start, end)
                category.image.save(f'{slug}.jpg', image_file, save=True)
                self.stdout.write(f"  category {slug}: collage({', '.join(data['keywords'])})")
            categories[data['name']] = category
        return categories

    def _seed_products(self, categories, shops, reset_images=False):
        for cat_name, items in PRODUCTS_BY_CATEGORY.items():
            category = categories[cat_name]
            color_start, color_end = next(c['colors'] for c in CATEGORY_DATA if c['name'] == cat_name)
            highlights = CATEGORY_HIGHLIGHTS.get(cat_name, [])

            for idx, item in enumerate(items):
                name = item['name']
                # Derived from the name itself (not list position) so re-ordering or
                # inserting products never shifts another product's identity.
                sku = f"SI-{slugify(name).upper()}"[:50]
                existing = Product.objects.filter(sku=sku).first()
                if existing and not reset_images:
                    continue

                highlight_text = '\n'.join(f'- {h}' for h in highlights)

                if existing:
                    product = existing
                    shop = product.shop
                else:
                    shop = shops[idx % len(shops)]
                    rating_avg = Decimal(str(round(random.uniform(3.8, 4.9), 1)))
                    rating_count = random.randint(8, 240)
                    stock = random.randint(0, 60)

                    product = Product.objects.create(
                        shop=shop,
                        category=category,
                        name=name,
                        sku=sku,
                        short_description=f'{name} - a top pick in {cat_name}.',
                        description=(
                            f"{name} from {shop.name}, hand-picked for our {cat_name} collection.\n\n"
                            f"Highlights:\n{highlight_text}\n\n"
                            f"Every order ships in quality-checked packaging and is backed by our "
                            f"7-day easy return policy - track, return, or cancel anytime from your orders page."
                        ),
                        price=Decimal(str(item['price'])),
                        compare_at_price=Decimal(str(item['compare_at'])),
                        stock_quantity=stock,
                        status=Product.Status.PUBLISHED,
                        is_active=True,
                        is_featured=item['featured'],
                        rating_avg=rating_avg,
                        rating_count=rating_count,
                    )

                image_file, source = get_product_photo(item['keyword'], product.slug, color_start, color_end)
                product_image = product.images.filter(is_primary=True).first() or ProductImage(product=product, is_primary=True)
                product_image.image.save(f'{product.slug}.jpg', image_file, save=True)
                self.stdout.write(f"  product {product.slug}: {source}({item['keyword']})")
