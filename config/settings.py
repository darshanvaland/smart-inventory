"""
Django settings for config project (Smart Inventory e-commerce marketplace).
"""

from pathlib import Path
from datetime import timedelta
from decouple import config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-0oeuv*4z--gf6+bfc0iey16k*4e!&j(*bo-_ap=klbgjdhzy$@')

DEBUG = config('DEBUG', default=True, cast=bool)

ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='localhost,127.0.0.1', cast=lambda v: [s.strip() for s in v.split(',')])

SITE_NAME = config('SITE_NAME', default='Smart Inventory')
SITE_DOMAIN = config('SITE_DOMAIN', default='localhost:8000')
SITE_URL = config('SITE_URL', default='http://localhost:8000')

# Application definition

INSTALLED_APPS = [
    # Admin theme - must come before django.contrib.admin
    'unfold',
    'unfold.contrib.filters',
    'unfold.contrib.forms',

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',
    'django.contrib.sitemaps',
    'django.contrib.humanize',

    # 3rd party
    'rest_framework',
    'rest_framework.authtoken',
    'django_filters',
    'widget_tweaks',

    # local apps
    'core',
    'accounts',
    'vendors',
    'products',
    'inventory',
    'cart',
    'wishlist',
    'orders',
]

SITE_ID = 1

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.site_meta',
                'core.context_processors.header_counts',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

STATICFILES_DIRS = [BASE_DIR / 'static']

# Database

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/accounts/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

# -----------------------------------------------------------------
# REST Framework
# -----------------------------------------------------------------
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.TokenAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# -----------------------------------------------------------------
# Business rules
# -----------------------------------------------------------------
CART_SESSION_ID = 'cart'
ORDER_CANCELLABLE_STATUSES = ['pending', 'confirmed', 'processing']
RETURN_WINDOW_DAYS = 7
FREE_SHIPPING_THRESHOLD = 999
DEFAULT_SHIPPING_CHARGE = 49
TAX_PERCENT = 0  # inclusive pricing by default

# -----------------------------------------------------------------
# Admin theme (django-unfold)
# -----------------------------------------------------------------
from django.templatetags.static import static
from django.urls import reverse_lazy


def badge_vendor_pending(request):
    try:
        from vendors.models import Shop
        return str(Shop.objects.filter(status='pending').count())
    except Exception:
        return '0'


def badge_return_requests(request):
    try:
        from orders.models import ReturnRequest
        return str(ReturnRequest.objects.filter(status='requested').count())
    except Exception:
        return '0'


UNFOLD = {
    'SITE_TITLE': 'Smart Inventory Admin',
    'SITE_HEADER': 'Smart Inventory',
    'SITE_SUBHEADER': 'Marketplace Control Center',
    'SITE_URL': '/',
    'SHOW_HISTORY': True,
    'SHOW_VIEW_ON_SITE': True,
    'SHOW_BACK_BUTTON': True,
    'COLORS': {
        'primary': {
            '50': '239 246 255', '100': '219 234 254', '200': '191 219 254',
            '300': '147 197 253', '400': '96 165 250', '500': '59 130 246',
            '600': '37 99 235', '700': '29 78 216', '800': '30 64 175',
            '900': '30 58 138', '950': '23 37 84',
        },
    },
    'SIDEBAR': {
        'show_search': True,
        'show_all_applications': False,
        'navigation': [
            {
                'title': 'Dashboard',
                'separator': True,
                'items': [
                    {
                        'title': 'Overview',
                        'icon': 'dashboard',
                        'link': reverse_lazy('admin:index'),
                    },
                ],
            },
            {
                'title': 'Catalog',
                'separator': True,
                'items': [
                    {'title': 'Categories', 'icon': 'category', 'link': reverse_lazy('admin:products_category_changelist')},
                    {'title': 'Products', 'icon': 'inventory_2', 'link': reverse_lazy('admin:products_product_changelist')},
                    {'title': 'Reviews', 'icon': 'rate_review', 'link': reverse_lazy('admin:products_review_changelist')},
                ],
            },
            {
                'title': 'Vendors',
                'separator': True,
                'items': [
                    {
                        'title': 'Shops',
                        'icon': 'storefront',
                        'link': reverse_lazy('admin:vendors_shop_changelist'),
                        'badge': badge_vendor_pending,
                    },
                ],
            },
            {
                'title': 'Sales',
                'separator': True,
                'items': [
                    {'title': 'Orders', 'icon': 'shopping_cart', 'link': reverse_lazy('admin:orders_order_changelist')},
                    {
                        'title': 'Return Requests',
                        'icon': 'assignment_return',
                        'link': reverse_lazy('admin:orders_returnrequest_changelist'),
                        'badge': badge_return_requests,
                    },
                ],
            },
            {
                'title': 'Inventory',
                'separator': True,
                'items': [
                    {'title': 'Stock Ledger', 'icon': 'warehouse', 'link': reverse_lazy('admin:inventory_stocktransaction_changelist')},
                ],
            },
            {
                'title': 'Customers',
                'separator': True,
                'items': [
                    {'title': 'Users', 'icon': 'group', 'link': reverse_lazy('admin:accounts_user_changelist')},
                    {'title': 'Addresses', 'icon': 'home_pin', 'link': reverse_lazy('admin:accounts_address_changelist')},
                ],
            },
            {
                'title': 'Settings',
                'separator': True,
                'items': [
                    {'title': 'Site Settings & SEO', 'icon': 'settings', 'link': reverse_lazy('admin:core_sitesettings_changelist')},
                ],
            },
        ],
    },
}
