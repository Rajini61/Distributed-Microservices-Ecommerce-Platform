import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Find products-grid and add product cards inside it
grid_start = c.find('products-grid')
if grid_start >= 0:
    # Find the closing div of products-grid
    grid_end = c.find('</div>', grid_start + len('products-grid'))
    if grid_end >= 0:
        # Insert product cards before the closing div
        product_card = '''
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
    </div>'''
    
    # Insert before the closing div
    c = c[:grid_end] + product_card + c[grid_end:]
    print('Added product card inside products-grid')
    
with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('Template updated')
print('product-card in template:', 'product-card' in c)
print('products-grid in template:', 'products-grid' in c)