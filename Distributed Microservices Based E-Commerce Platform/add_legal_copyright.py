import os

path = 'products/templates/product_listing.html'
full_path = os.path.join('D:\\Python Project\\Distributed Microservices Based E-Commerce Platform\\ecommerce_platform', path)
with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
    c = f.read()

# Find the footer-inner and add legal and copyright sections
inner_start = c.find('footer-inner">')
if inner_start >= 0:
    # Find where the footer-inner content ends
    # Look for the closing pattern
    search_start = c.find('<!-- Footer columns -->', inner_start)
    if search_start >= 0:
        # Find the closing div of footer-inner
        div_end = c.find('</div>', search_start + len('<!-- Footer columns -->'))
        if div_end >= 0:
            # Insert legal and copyright after the footer columns
            legal_html = '      <div class="footer-legal">\n        <a href="#">Revision History</a>\n        <a href="#">Contact</a>\n      </div>\n'
            copyright_html = '      <div class="footer-copyright">\n        <p>&copy; 2026 ShopZen. All rights reserved.</p>\n      </div>\n'
            
            c = c[:div_end] + legal_html + copyright_html + c[div_end:]
            print('Added legal and copyright sections')
            
with open(full_path, 'w', encoding='utf-8') as f:
    f.write(c)
    
print('footer-legal in template:', 'footer-legal' in c)
print('footer-copyright in c:', 'footer-copyright' in c)