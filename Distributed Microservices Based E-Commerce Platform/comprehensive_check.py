with open('products/templates/product_listing.html', 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

checks = {
    'product-main': 'product-main' in c,
    'product-filters': 'product-filters' in c,
    'products-grid': 'products-grid' in c,
    'filter-section': 'filter-section' in c,
    'filter-title': 'filter-title' in c,
    'filter-list': 'filter-list' in c,
    'filter-item': 'filter-item' in c,
    'product-card': 'product-card' in c,
    'product-image-wrapper': 'product-image-wrapper' in c,
    'product-name': 'product-name' in c,
    'product-price': 'product-price' in c,
    'product-brand': 'product-brand' in c,
    'no-products': 'no-products' in c,
    'sort-section': 'sort-section' in c,
    'sort-select': 'sort-select' in c,
    'footer-wrapper': 'footer-wrapper' in c,
    'footer-inner': 'footer-inner' in c,
    'footer-brand': 'footer-brand' in c,
    'footer-column': 'footer-column' in c,
    'footer-links': 'footer-links' in c,
    'footer-legal': 'footer-legal' in c,
    'header': 'product-header' in c,
    'header-inner': 'header-inner' in c,
    'logo-image': 'header-logo__image' in c,
    'search-form': 'searchForm' in c,
    'nav-links': 'header-link' in c,
    'cart-badge': 'cart-badge' in c,
    'loading-spinner': 'loading-spinner' in c,
    'products-container': 'products-container' in c,
}

print('Product Listing Template Checks:')
all_pass = True
for check, result in checks.items():
    status = 'PASS' if result else 'FAIL'
    if not result:
        all_pass = False
    print('  ' + check + ': ' + status)

with open('users/static/css/product-listing.css', 'r', encoding='utf-8', errors='replace') as f:
    css = f.read()

css_checks = {
    'header CSS': '.product-header' in css,
    'footer CSS': '.footer-wrapper' in css,
    'responsive @media': '@media' in css,
    'grid template columns': 'grid-template-columns' in css,
    'max-width 1024': '1024px' in css,
    'max-width 768': '768px' in css,
    'logo sizing': 'max-width: 110px' in css or 'width: 110px' in css,
    'height auto': 'height: auto' in css,
    'object-fit contain': 'object-fit: contain' in css,
}

print('\\nProduct Listing CSS Checks:')
css_all_pass = True
for check, result in css_checks.items():
    status = 'PASS' if result else 'FAIL'
    if not result:
        css_all_pass = False
    print('  ' + check + ': ' + status)

footer_copyright = 'footer-copyright' in c
print('\\nfooter-copyright: ' + ('PASS' if footer_copyright else 'FAIL'))

if not footer_copyright:
    css_all_pass = False

print('\\n=== Overall: ' + ('ALL PASS' if all_pass and css_all_pass and footer_copyright else 'SOME FAILURES') + ' ===')
"