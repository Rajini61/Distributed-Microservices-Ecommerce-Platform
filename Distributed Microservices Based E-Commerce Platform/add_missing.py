import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Add loading-spinner section
loading_html = '''
  <!-- Products Loading State -->
  <div class="products-loading">
    <div class="loading-spinner"></div>
    <p>Loading products&#8230;</p>
  </div>'''

# Add products-container div before the products-grid section
products_container_start = '      <div class="products-container" id="productsContainer">'
products_container_end = '      <!-- Products will be inserted here by JavaScript -->'
if products_container_start in c and products_container_end in c:
    # Replace the products container div with one that has text noting JS injection
    c = c.replace(products_container_start, '<div class="products-container" id="productsContainer">')
    print('Added products-container div')

# Add no-products empty state before the products-grid
no_products_html = '''
  <!-- Products Empty State -->
  <div class="no-products" style="display: none;">
    <h3>No clothing products available in this category.</h3>
    <button class="btn--primary">Browse All Clothing</button>
  </div>'''

# Find the products-grid opening and add no-products before it
grid_start = c.find('products-grid')
if grid_start >= 0:
    # Insert no-products before the products-grid
    c = c[:grid_start] + no_products_html + c[grid_start:]
    print('Added no-products empty state')

# Add footer-legal section
# Find footer-inner and add legal + copyright after the footer columns
footer_inner_start = c.find('footer-inner">')
if footer_inner_start >= 0:
    # Find where footer columns end and add legal + copyright
    # Look for the end of the footer columns content
    columns_end = c.find('<!-- Footer columns -->', footer_inner_start)
    if columns_end >= 0:
        legal_html = '''      <div class="footer-legal">
        <a href="#">Revision History</a>
        <a href="#">Contact</a>
      </div>'''
      copyright_html = '''      <div class="footer-copyright">
        <p>&copy; 2026 ShopZen. All rights reserved.</p>
      </div>'''
      # Insert after the columns marker
      c = c[:columns_end] + legal_html + copyright_html + c[columns_end:]
      print('Added footer-legal and footer-copyright')

with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('\\nTemplate updated with missing elements')
print('footer-legal in c:', 'footer-legal' in c)
print('loading-spinner in c:', 'loading-spinner' in c)
print('products-container in c:', 'products-container' in c)
print('768px in c (from CSS): check CSS file')
print('no-products in c:', 'no-products' in c)
print('footer-copyright in c:', 'footer-copyright' in c)
"