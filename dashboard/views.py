from django.shortcuts import render
from django.contrib.auth.decorators import login_required , user_passes_test
from accounts.models import User
from products.models  import Product

# Create your views here.

def is_admin(user):
    return user.is_authenticated and user.role == User.Role.ADMIN

# @login_required
# @user_passes_test(is_admin)
def dashboard_home(request):
    context = {
        'total_users' : User.objects.count(),
        'total_vednors' : User.objects.filter(role=User.Role.VENDOR).count(),
        'total_products' : Product.objects.count(),
    }   
    return render(request, 'dashboard/home.html' , context)

@login_required
@user_passes_test(is_admin)
def vendor_list(request):
    vendors = User.objects.filter(role=User.Role.VENDOR)
    return render(request, 'dashboard/vendors.html' , vendors)

@login_required
@user_passes_test(is_admin)
def product_list(request):
    products = Product.objects.select_related('vendor').all()
    vendor_id = request.GET.get('vendor')
    if vendor_id:
        products = products.filter(vendor_id=vendor_id)
    vendors = User.objects.filter(role=User.Role.VENDOR)
    return render(request, 'dashboard/products.html', {
        'products': products,
        'vendors': vendors,
        'selected_vendor': vendor_id,
    })