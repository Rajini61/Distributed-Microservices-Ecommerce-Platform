import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Add loading-spinner section
if 'products-loading' not in c:
    c = c.replace('products-loading', '  <!-- Products Loading State -->\n  <div class="products-loading" style="display: none;">\n    <div class="loading-spinner"></div>\n    <p>Loading products&#8230;</p>\n  </div>' + c[c.find('products-loading'):])
    print('Added loading-spinner')

# Add no-products empty state before products-grid
no_products_html = '''  <!-- Products Empty State -->
  <div class="no-products" style="display: none;">
    <h3>No clothing products available in this category.</h3>
    <button class="btn--primary">Browse All Clothing</button>
  </div>'''
grid_start = c.find('products-grid')
if grid_start >= 0:
    c = c[:grid_start] + no_products_html + c[grid_start:]
    print('Added no-products empty state')

# Add footer-legal and copyright after footer columns
footer_inner_start = c.find('footer-inner\">')
if footer_inner_start >= 0:
    columns_marker = '<!-- Footer columns -->'
    columns_pos = c.find(columns_marker)
    if columns_pos >= 0:
        legal_html = '      <div class="footer-legal">\n        <a href="#">Revision History</a>\n        <a href="#">Contact</a>\n      </div>\n'
        copyright_html = '      <div class="footer-copyright">\n        <p>&copy; 2026 ShopZen. All rights reserved.</p>\n      </div>\n'
        c = c[:columns_pos + len(columns_marker)] + legal_html + copyright_html + c[columns_pos + len(columns_marker):]
        print('Added footer-legal and footer-copyright')

with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('\\nTemplate updated')
print('footer-legal in c:', 'footer-legal' in c)
print('no-products in c:', 'no-products' in c)
"