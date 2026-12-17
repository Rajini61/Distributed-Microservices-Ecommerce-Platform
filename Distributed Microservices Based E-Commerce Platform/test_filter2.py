from products.models import Product
from django.db.models import Q

qs = Product.objects.filter(is_active=True, gender='Men').filter(Q(product_type__iexact='Shirts') | Q(category_type__icontains='Shirts'))
print('Men Shirts:', qs.count())
[print(p.product_name, p.product_type, p.category_type) for p in qs[:5]]