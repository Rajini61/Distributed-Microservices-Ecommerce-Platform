import os

path = 'ecommerce_platform/products/templates/product_listing.html'
full_path = os.path.join(path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Add footer-legal after footer columns
footer_inner_start = c.find('footer-inner')
if footer_inner_start >= 0:
    # Find where footer-copyright begins
    columns_end = c.find('footer-copyright', footer_inner_start)
    if columns_end >= 0:
        # Insert footer-legal before the copyright
        legal_html = '\n      <div class="footer-legal">\n        <a href="#">Revision History</a>\n        <a href="#">Contact</a>\n      </div>'
        c = c[:columns_end] + legal_html + c[columns_end:]
        print('Added footer-legal')
    else:
        print('Could not find footer-copyright position')

with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    f.close()

print('footer-legal in c:', 'footer-legal' in c)