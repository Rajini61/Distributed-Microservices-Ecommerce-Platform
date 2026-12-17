from products.models import Product
from django.db.models import Q

test_categories = ['men', 'women', 'ethnic-wear', 'casual-wear', 'formal-wear', 'traditional-wear', 'accessories', 'new-arrivals', 'sale']

for cat in test_categories:
    cat_slug = cat.lower().replace(' ', '-').replace("'", '') if cat else ''
    products_qs = Product.objects.filter(is_active=True)
    
    if cat_slug in ('men', 'mens'):
        products_qs = products_qs.filter(gender__iexact='Men')
    elif cat_slug in ('women', 'women'):
        products_qs = products_qs.filter(gender__iexact='Women')
    elif cat_slug in ('kids', 'kids'):
        products_qs = products_qs.filter(gender__iexact='Kids')
    elif cat_slug in ('unisex',):
        products_qs = products_qs.filter(gender='Unisex')
    elif cat_slug in ('ethnic-wear',):
        products_qs = products_qs.filter(category_type__icontains='ethnic')
    elif cat_slug in ('casual-wear',):
        products_qs = products_qs.filter(category_type__icontains='casual')
    elif cat_slug in ('formal-wear',):
        products_qs = products_qs.filter(category_type__icontains='formal')
    elif cat_slug in ('traditional-wear',):
        products_qs = products_qs.filter(category_type__icontains='traditional')
    elif cat_slug in ('accessories',):
        products_qs = products_qs.filter(Q(category_type__icontains='accessory') | Q(product_type__icontains='accessory'))
    elif cat_slug == 'new-arrivals':
        products_qs = products_qs.order_by('-created_at')
    elif cat_slug == 'sale':
        pass
    
    count = products_qs.count()
    products = list(products_qs[:3])
    product_names = [p.product_name for p in products]
    print(f'{cat:20s} -> {count} products: {product_names}')