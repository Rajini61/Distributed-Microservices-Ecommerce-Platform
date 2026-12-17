from products.models import Product

qs = Product.objects.filter(is_active=True, category_type='jeans')
print('Jeans category_type:', qs.count())
[print(p.product_name, p.gender, p.category_type) for p in qs[:5]]

qs2 = Product.objects.filter(is_active=True, gender='Men', category_type__icontains='shirt')
print('Men shirts category_type:', qs2.count())
[print(p.product_name, p.gender, p.category_type) for p in qs2[:5]]