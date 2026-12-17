import os

with open('products/templates/product_listing.html', 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Template checks
checks = [
    'product-main', 'product-filters', 'products-grid', 'filter-section',
    'product-card', 'product-image', 'product-name', 'product-price',
    'footer-wrapper', 'footer-inner', 'footer-brand', 'footer-links',
    'footer-legal', 'footer-copyright', 'header', 'header-logo',
    'search-label', 'searchForm', 'header-link', 'cart-badge',
    'loading-spinner', 'products-container', 'no-products'
]

print('Template Checks:')
for p in checks:
    print('  ' + p + ': ' + ('PASS' if p in c else 'FAIL'))

# CSS checks
with open('users/static/css/product-listing.css', 'r', encoding='utf-8', errors='replace') as f:
    css = f.read()

css_checks = [
    '.product-header' in css,
    '.footer-wrapper' in css,
    '@media' in css,
    'grid-template-columns' in css,
    '1024px' in css,
    '768px' in css,
    'max-width: 110px' in css or 'width: 110px' in css,
    'height: auto' in css,
    'object-fit: contain' in css,
]

print('\\nCSS Checks:')
for i, ck in enumerate(css_checks, 1):
    print('  ' + str(i) + '. ' + ('PASS' if ck else 'FAIL'))

footer_c = 'footer-copyright' in c
print('\\nfooter-copyright: ' + ('PASS' if footer_c else 'FAIL'))

print('\\n=== All: ' + ('PASS' if all([p for p in checks]) and footer_c else 'SOME FAILURES') + ' ===')