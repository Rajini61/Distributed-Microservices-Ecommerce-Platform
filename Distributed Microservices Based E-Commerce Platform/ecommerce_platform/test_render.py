import django, os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_platform.settings')
os.chdir(r'D:\Python Project\Distributed Microservices Based E-Commerce Platform\ecommerce_platform')
django.setup()

from django.test import RequestFactory
from users.views import vendor_dashboard
from users.models import User

# Create a mock request
factory = RequestFactory()
request = factory.get('/dashboard/vendor/')

# Add session
request.session = {'user_id': 1, 'user_role': 'vendor', 'user_name': 'Test User'}
request.session['vendor_status'] = 'Approved'

# Try to render the view
try:
    response = vendor_dashboard(request)
    print(f"✓ vendor_dashboard rendered successfully")
    print(f"  Template: {response.template_name}")
    print(f"  Status code: {response.status_code}")
    print(f"  Context keys: {list(response.context_data.keys()) if hasattr(response, 'context_data') else 'N/A'}")
except Exception as e:
    print(f"✗ Error rendering vendor_dashboard: {e}")
    import traceback
    traceback.print_exc()

# Test with section parameter
request2 = factory.get('/dashboard/vendor/?section=overview')
request2.session = {'user_id': 1, 'user_role': 'vendor', 'user_name': 'Test User'}
request2.session['vendor_status'] = 'Approved'

try:
    response2 = vendor_dashboard(request2)
    print(f"\n✓ vendor_dashboard with ?section=overview rendered successfully")
    print(f"  Template: {response2.template_name}")
except Exception as e:
    print(f"\n✗ Error rendering vendor_dashboard with section: {e}")
    import traceback
    traceback.print_exc()

# Test with section in URL path
request3 = factory.get('/dashboard/vendor/overview/')
request3.session = {'user_id': 1, 'user_role': 'vendor', 'user_name': 'Test User'}
request3.session['vendor_status'] = 'Approved'

try:
    response3 = vendor_dashboard(request3, section='overview')
    print(f"\n✓ vendor_dashboard with /overview/ URL rendered successfully")
    print(f"  Template: {response3.template_name}")
except Exception as e:
    print(f"\n✗ Error rendering vendor_dashboard with URL section: {e}")
    import traceback
    traceback.print_exc()