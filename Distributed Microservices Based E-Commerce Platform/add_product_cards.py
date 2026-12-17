import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Add product cards grid after the empty state section
empty_state_marker = '<!-- Products Empty State -->'
product_cards_html = '''
  <!-- Sample Product Cards Grid -->
  <div class="products-grid">
    <div class="product-card">
      <div class="product-image">
        <img src="{% static 'image/product1.jpg' %}" alt="Product" class="product-image__img">
        <span class="product-badge badge-new">New</span>
      </div>
      <div class="product-info">
        <div class="product-brand">Brand Name</div>
        <h3 class="product-name">Product Name</h3>
        <div class="product-price">
          <span class="product-price-new">$49.99</span>
          <span class="product-price-old">$69.99</span>
          <span class="product-discount">29% Off</span>
        </div>
        <div class="product-gender">Men</div>
        <div class="product-stock">In stock</div>
      </div>
      <div class="product-actions">
        <button class="product-action-btn product-action-btn--outline">View</button>
        <button class="product-action-btn product-action-btn--primary">Add to Cart</button>
      </div>
    </div>
    <!-- Add more product cards as needed -->
  </div>'''

if empty_state_marker in c:
    c = c.replace(empty_state_marker, empty_state_marker + product_cards_html)
    print('Added product cards grid after empty state')
else:
    # Try finding the products-grid div
    grid_marker = 'products-grid'
    if grid_marker in c:
        print('products-grid already exists')
    else:
        # Add products-grid div before the empty state
        empty_state_start = c.find(empty_state_marker)
        if empty_state_start >= 0:
            c = c[:empty_state_start] + '<div class="products-grid">' + c[empty_state_start:]
            print('Added products-grid div before empty state')
    
with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('\\nTemplate updated')
print('product-card in template:', 'product-card' in c)
print('products-grid in template:', 'products-grid' in c)