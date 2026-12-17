import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\Python Project\Distributed Microservices Based E-Commerce Platform\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

checks = {
    'product-main': 'product-main' in c,
    'product-filters': 'product-filters' in c,
    'products-grid': 'products-grid' in c,
    'product-card': 'product-card' in c,
    'product-image': 'product-image' in c,
    'product-name': 'product-name' in c,
    'product-price': 'product-price' in c,
    'product-brand': 'product-brand' in c,
    'footer-wrapper': 'footer-wrapper' in c,
    'footer-inner': 'footer-inner' in c,
    'footer-brand': 'footer-brand' in c,
    'footer-links': 'footer-links' in c,
    'footer-legal': 'footer-legal' in c,
    'footer-copyright': 'footer-copyright' in c,
    'header': 'product-header' in c,
    'header-logo': 'header-logo' in c,
    'search-label': 'search-label' in c,
    'searchForm': 'searchForm' in c,
    'header-link': 'header-link' in c,
    'cart-badge': 'cart-badge' in c,
    'loading-spinner': 'loading-spinner' in c,
    'products-container': 'products-container' in c,
    'no-products': 'no-products' in c,
    '768px': '768px' in c,
}

print('Product Listing Template Checks:')
all_pass = True
for check, result in checks.items():
    status = 'PASS' if result else 'FAIL'
    if not result:
        all_pass = False
    print(f'  {check}: {status}')

overall = 'ALL PASS' if all_pass else 'SOME FAILURES'
print(f'\n=== Overall: {overall} ===')