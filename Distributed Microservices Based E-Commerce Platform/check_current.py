import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Find header section
idx = c.find('<header class="product-header"')
if idx >= 0:
    print('Header at', idx)
    print(c[idx:idx+600])

# Find footer section  
idx = c.find('footer-wrapper')
if idx >= 0:
    print('\nFooter at', idx)
    print(c[idx:idx+600])
PYEOF