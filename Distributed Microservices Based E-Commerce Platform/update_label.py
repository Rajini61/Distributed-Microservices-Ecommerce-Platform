import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Find the search form and update the label
old_label = '<label class="sr-only" for="productSearch">Search products</label>'
new_label = '<label class="search-label" for="productSearch">Search products</label>'

if old_label in c:
    c = c.replace(old_label, new_label)
    print('Updated search label')
else:
    print('Label not found with exact match')
    # Try finding it differently
    idx = c.find('sr-only')
    if idx >= 0:
        print('Found sr-only at', idx)
        
with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('Template updated')
print('search-label in template:', 'search-label' in c)