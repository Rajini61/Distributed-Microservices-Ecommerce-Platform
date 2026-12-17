import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_platform.settings')
os.chdir(r'D:\Python Project\Distributed Microservices Based E-Commerce Platform\ecommerce_platform')
django.setup()
from django.urls import reverse

print('Testing vendor dashboard URLs:')
print(f'  vendor_dashboard (default): {reverse("vendor_dashboard")}')
print(f'  vendor_dashboard?section=overview: /dashboard/vendor/?section=overview')
print(f'  vendor_dashboard?section=catalogue: /dashboard/vendor/?section=catalogue')
print(f'  vendor_dashboard?section=orders: /dashboard/vendor/?section=orders')
print(f'  vendor_dashboard?section=payments: /dashboard/vendor/?section=payments')
print(f'  vendor_dashboard?section=business_profile: /dashboard/vendor/?section=business_profile')
print(f'  vendor_dashboard?section=my_profile: /dashboard/vendor/?section=my_profile')

print()
print('Sidebar link URLs:')
print(f'  Overview link: {reverse("vendor_dashboard")}?section=overview')
print(f'  Catalogue link: {reverse("vendor_dashboard")}?section=catalogue')
print(f'  Orders link: {reverse("vendor_dashboard")}?section=orders')
print(f'  Payments link: {reverse("vendor_dashboard")}?section=payments')
print(f'  Business Profile link: {reverse("vendor_dashboard")}?section=business_profile')
print(f'  My Profile link: {reverse("vendor_dashboard")}?section=my_profile')
print(f'  Sign Out link: {reverse("logout")}')