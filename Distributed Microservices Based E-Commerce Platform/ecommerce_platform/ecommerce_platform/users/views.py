from datetime import timedelta
from urllib.parse import urlencode

from django.contrib import messages
from django.db.models import Case, IntegerField, Max, Min, Q, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from orders.models import Order
from products.forms import ProductForm
from products.models import Product
from users.views import role_required


def products(request):
    return render(request, 'products.html')


def _build_filter_url(path, current_params, **updates):
    """Return a URL retaining current query params with requested updates."""
    params = current_params.copy()
    for key, val in updates.items():
        if val is None or val == '' or val == 'all':
            params.pop(key, None)
        else:
            params[key] = str(val)
    query_str = urlencode(params)
    return f"{path}?{query_str}" if query_str else path


def product_listing(request):
    products_qs = Product.objects.filter(is_active=True).select_related('user')

    # Query parameters
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    gender = request.GET.get('gender', '').strip()
    product_type = request.GET.get('type', request.GET.get('product_type', '')).strip()
    brand = request.GET.get('brand', '').strip()
    size = request.GET.get('size', '').strip()
    color = request.GET.get('color', '').strip()
    fabric = request.GET.get('fabric', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'featured').strip()

    # Normalize category slug (e.g. "Western Wear" -> "western-wear")
    cat_slug = category.lower().replace(' ', '-').replace("'", '')

    # Apply Category-level Filter
    if cat_slug in ('men', 'mens'):
        products_qs = products_qs.filter(gender__iexact='Men')
        active_category = 'men'
        category_label = 'Men'
    elif cat_slug in ('women', 'women'):
        products_qs = products_qs.filter(gender__iexact='Women')
        active_category = 'women'
        category_label = 'Women'
    elif cat_slug in ('kids', 'kids'):
        products_qs = products_qs.filter(gender__iexact='Kids')
        active_category = 'kids'
        category_label = 'Kids'
    elif cat_slug in ('unisex',):
        products_qs = products_qs.filter(gender='Unisex')
        active_category = 'unisex'
        category_label = 'Unisex'

    # ... (rest of the existing code continues)