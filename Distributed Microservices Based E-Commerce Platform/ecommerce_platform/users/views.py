import re
from functools import wraps
from datetime import date, timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from users.models import User
from products.models import Product
from orders.models import Order
from payments.models import Payment
from users.crypto import decrypt_text
from users.tokens import (
    build_password_reset_uid,
    get_user_from_uidb64,
    password_reset_token,
)

VALID_GENDERS = ['male', 'female', 'other', 'non-binary', 'prefer-not-to-say']


def role_required(role):
    """Only allow signed-in users with the given role."""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.session.get('user_id'):
                messages.error(request, 'Please sign in to continue.')
                return redirect('login')

            if request.session.get('user_role') != role:
                messages.error(request, 'You do not have permission to access that page.')
                return redirect('home')

            # Vendors only get access after an administrator approves them.
            if role == 'vendor':
                vendor = User.objects.filter(
                    id=request.session.get('user_id')
                ).first()
                if vendor is None or vendor.vendor_status != 'Approved':
                    messages.error(
                        request,
                        'Your vendor account is pending administrator approval.'
                    )
                    return redirect('login')

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


def users(request):
    return render(request, 'users.html')


def login(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        # Check empty fields
        if not email or not password:
            messages.error(request, 'Please enter email and password.')
            return render(request, 'login.html', {'active_tab': 'login'})

        # Find user using email
        user = User.objects.filter(email__iexact=email).first()

        # Verify password (check_password compares the submitted password
        # against the stored hash; make_password creates a new hash)
        if user is None or not check_password(password, user.password):
            messages.error(request, 'Invalid email or password.')
            return render(request, 'login.html', {'active_tab': 'login'})

        # Check account status
        if not user.is_active:
            messages.error(request, 'Your account is inactive.')
            return render(request, 'login.html', {'active_tab': 'login'})

        # Vendors may only sign in after an administrator approves them.
        if user.role == 'vendor' and user.vendor_status != 'Approved':
            if user.vendor_status == 'Rejected':
                messages.error(
                    request,
                    'Your vendor application was rejected. '
                    'Please contact support for details.'
                )
            else:
                messages.error(
                    request,
                    'Your vendor application is still pending administrator '
                    'approval. You can sign in once it has been approved.'
                )
            return render(request, 'login.html', {'active_tab': 'login'})

        # Prevent session fixation and store user details in session
        request.session.cycle_key()
        request.session['user_id'] = user.id
        request.session['user_email'] = user.email
        request.session['user_role'] = user.role
        request.session['user_name'] = user.firstname

        # "Remember me" keeps the session for two weeks; otherwise the
        # session ends when the browser is closed.
        if request.POST.get('rememberMe'):
            request.session.set_expiry(1209600)
        else:
            request.session.set_expiry(0)

        messages.success(request, 'Login successful!')

        next_url = request.GET.get('next') or request.session.pop('post_login_next', None)
        if next_url and next_url.startswith('/') and not next_url.startswith('//'):
            return redirect(next_url)

        # Administrators and vendors land on their dashboards; customers go to the storefront.
        if user.role == 'administrator':
            return redirect('admin_dashboard')

        if user.role == 'vendor':
            return redirect('vendor_dashboard')

        return redirect('home')

    return render(request, 'login.html', {'active_tab': 'login'})


def logout(request):
    request.session.flush()
    messages.success(request, 'You have been signed out.')
    return redirect('login')


def _admin_stats():
    revenue = Payment.objects.filter(status='Success').aggregate(total=Sum('amount'))['total'] or 0
    today = timezone.localdate()
    daily_stats = []
    max_orders = 1
    total_week_orders = 0
    total_week_revenue = 0

    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        orders_count = Order.objects.filter(created_at__date=day).count()
        day_revenue = Payment.objects.filter(
            status='Success',
            created_at__date=day,
        ).aggregate(total=Sum('amount'))['total'] or 0
        total_week_orders += orders_count
        total_week_revenue += day_revenue
        max_orders = max(max_orders, orders_count)
        daily_stats.append({
            'label': day.strftime('%a'),
            'date': day.strftime('%d %b'),
            'orders': orders_count,
            'revenue': day_revenue,
        })

    for stat in daily_stats:
        stat['height'] = max(8, round((stat['orders'] / max_orders) * 100)) if stat['orders'] else 8

    pending_vendor_count = User.objects.filter(
        role='vendor',
        vendor_status='Pending',
    ).count()

    stats = {
        'users': User.objects.count(),
        'customers': User.objects.filter(role='customer').count(),
        'vendors': User.objects.filter(role='vendor').count(),
        'products': Product.objects.count(),
        'orders': Order.objects.count(),
        'revenue': revenue,
        'pending_vendors': pending_vendor_count,
        'week_orders': total_week_orders,
        'week_revenue': total_week_revenue,
    }
    return {'stats': stats, 'daily_stats': daily_stats}


# Create your views here.
def vendor_dashboard(request):
    user_id = request.session.get('user_id')
    if not user_id:
        messages.error(request, 'Please sign in to continue.')
        return redirect('login')

    vendor = User.objects.filter(id=user_id).first()
    if vendor is None or vendor.role != 'vendor':
        messages.error(request, 'You do not have permission to access that page.')
        return redirect('home')

    # A vendor whose application is still pending (or was rejected) must not
    # reach the dashboard, even if they have an active session.
    if vendor.vendor_status != 'Approved':
        messages.error(
            request,
            'Your vendor account is pending administrator approval.'
        )
        return redirect('home')

    revenue = (
        Payment.objects.filter(status='Success', order__product_id__user=vendor)
        .aggregate(total=Sum('amount'))['total']
        or 0
    )
    today = timezone.localdate()
    daily_stats = []
    max_orders = 1
    total_week_orders = 0
    total_week_revenue = 0

    vendor_orders = Order.objects.filter(product_id__user=vendor)
    vendor_payments = Payment.objects.filter(order__product_id__user=vendor)

    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        orders_count = vendor_orders.filter(created_at__date=day).count()
        day_revenue = (
            Payment.objects.filter(
                status='Success',
                order__product_id__user=vendor,
                created_at__date=day,
            ).aggregate(total=Sum('amount'))['total']
            or 0
        )
        total_week_orders += orders_count
        total_week_revenue += day_revenue
        max_orders = max(max_orders, orders_count)
        daily_stats.append({
            'label': day.strftime('%a'),
            'date': day.strftime('%d %b'),
            'orders': orders_count,
            'revenue': day_revenue,
        })

    for stat in daily_stats:
        stat['height'] = max(8, round((stat['orders'] / max_orders) * 100)) if stat['orders'] else 8

    products = Product.objects.filter(user=vendor)
    product_matches = products.order_by('-created_at')
    order_matches = vendor_orders.select_related('product_id', 'user_id').order_by('-created_at')
    payment_matches = vendor_payments.select_related('order', 'user').order_by('-created_at')

    search_query = request.GET.get('q', '').strip()
    if search_query:
        product_matches = product_matches.filter(
            Q(product_name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(product_type__icontains=search_query)
            | Q(gender__icontains=search_query)
        )

        order_query = (
            Q(product_name__icontains=search_query)
            | Q(order_status__icontains=search_query)
            | Q(user_id__firstname__icontains=search_query)
            | Q(user_id__lastname__icontains=search_query)
            | Q(user_id__email__icontains=search_query)
        )
        payment_query = (
            Q(status__icontains=search_query)
            | Q(payment_type__icontains=search_query)
            | Q(utr_no__icontains=search_query)
            | Q(bank_name__icontains=search_query)
            | Q(user__email__icontains=search_query)
            | Q(order__product_name__icontains=search_query)
        )

        if search_query.isdigit():
            numeric = int(search_query)
            order_query |= Q(order_id=numeric)
            payment_query |= Q(id=numeric) | Q(order__order_id=numeric)

        order_matches = order_matches.filter(order_query)
        payment_matches = payment_matches.filter(payment_query)

    search_counts = {
        'products': product_matches.count(),
        'orders': order_matches.count(),
        'payments': payment_matches.count(),
    }

    units_sold = vendor_orders.aggregate(total=Sum('quantity'))['total'] or 0

    context = {
        'vendor': vendor,
        'stats': {
            'products': products.count(),
            'active_products': products.filter(is_active=True).count(),
            'low_stock': products.filter(quantity__lte=5).count(),
            'orders': vendor_orders.count(),
            'units_sold': units_sold,
            'payments': vendor_payments.count(),
            'revenue': revenue,
            'week_orders': total_week_orders,
            'week_revenue': total_week_revenue,
        },
        'daily_stats': daily_stats,
        'search_query': search_query,
        'search_counts': search_counts,
        'recent_products': product_matches[:10],
        'recent_orders': _attach_order_payment_info(order_matches[:10]),
        'recent_payments': payment_matches[:10],
        'status_choices': Order.ORDER_STATUS_CHOICES,
    }
    return render(request, 'vendor_dashboard.html', context)


@role_required('customer')
def customer_dashboard(request):
    return render(request, 'customer_dashboard.html')


def home(request):
    active_products = Product.objects.filter(is_active=True).select_related('user')
    trending_products = list(active_products.order_by('-created_at')[:8])
    top_products = list(active_products.order_by('-quantity', '-created_at')[:3])
    recommended_products = list(active_products.order_by('-created_at')[8:12])
    if not recommended_products:
        recommended_products = list(active_products.order_by('-created_at')[:4])
    mens_products = list(active_products.filter(gender__iexact='Men').order_by('-created_at')[:4])
    womens_products = list(active_products.filter(gender__iexact='Women').order_by('-created_at')[:4])
    new_arrivals = list(active_products.order_by('-created_at')[:8])
    hero_product = trending_products[0] if trending_products else None
    home_product_count = (
        len(trending_products) + len(top_products) + len(recommended_products)
    )
    return render(request, 'home.html', {
        'trending_products': trending_products,
        'top_products': top_products,
        'recommended_products': recommended_products,
        'mens_products': mens_products,
        'womens_products': womens_products,
        'new_arrivals': new_arrivals,
        'hero_product': hero_product,
        'home_product_count': home_product_count,
    })


def about(request):
    return render(request, 'about.html')


def terms(request):
    return render(request, 'terms.html')


def privacy(request):
    return render(request, 'privacy.html')


def contact(request):
    if request.method == 'POST':
        full_name = request.POST.get('fullName', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        subject = request.POST.get('subject', '').strip()
        message_body = request.POST.get('message', '').strip()

        form_data = {
            'fullName': full_name,
            'email': email,
            'phone': phone,
            'subject': subject,
            'message': message_body,
        }

        def contact_error(message):
            messages.error(request, message)
            return render(request, 'contact.html', {'form_data': form_data}, status=400)

        if not full_name or not email or not subject or not message_body:
            return contact_error('Please fill in all required fields.')

        try:
            validate_email(email)
        except ValidationError:
            return contact_error('Please enter a valid email address.')

        if phone:
            digits = ''.join(ch for ch in phone if ch.isdigit())
            if not 7 <= len(digits) <= 15:
                return contact_error('Please enter a valid phone number (7 to 15 digits).')

        messages.success(
            request,
            'Thank you for contacting ShopZen. Our support team will get back to you soon.'
        )
        return redirect('contact')

    return render(request, 'contact.html')


def register(request):
    """Customer registration view: single streamlined registration form."""
    if request.method == 'POST':
        firstname = request.POST.get('firstName', '').strip()
        lastname = request.POST.get('lastName', '').strip()
        email = request.POST.get('email', '').strip().lower()
        mobile = request.POST.get('phone', '').strip()
        gender = request.POST.get('gender', '').strip().lower()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        form_data = {
            'firstName': firstname,
            'lastName': lastname,
            'email': email,
            'phone': mobile,
            'gender': gender,
        }

        def register_error(message):
            messages.error(request, message)
            return render(
                request,
                'register.html',
                {'form_data': form_data},
            )

        if not all([firstname, lastname, email, mobile, gender, password, confirm_password]):
            return register_error('Please fill in all required fields.')

        try:
            validate_email(email)
        except ValidationError:
            return register_error('Please enter a valid email address.')

        digits = ''.join(ch for ch in mobile if ch.isdigit())
        if not 10 <= len(digits) <= 15:
            return register_error('Please enter a valid phone number (10 to 15 digits).')

        if gender not in VALID_GENDERS:
            return register_error('Please select a valid gender.')

        if password != confirm_password:
            return register_error('Passwords do not match.')

        try:
            validate_password(password)
        except ValidationError as error:
            for msg in error.messages:
                messages.error(request, msg)
            return render(
                request,
                'register.html',
                {'form_data': form_data},
            )

        try:
            User.objects.create(
                firstname=firstname,
                lastname=lastname,
                email=email,
                password=make_password(password),
                mobile=mobile,
                address='',
                gender=gender,
                role='customer',
                is_active=True,
                is_verified=False,
            )
            messages.success(
                request,
                'Account created successfully! Please sign in.'
            )
            return redirect('login')
        except IntegrityError:
            return register_error('Registration failed. Please try again.')

    return render(request, 'register.html')


def customer_register(request):
    return register(request)


def _legacy_customer_register(request):
    if request.method == 'POST':
        firstname = request.POST.get('firstName', '').strip()
        lastname = request.POST.get('lastName', '').strip()
        mobile = request.POST.get('phone', '').strip()
        gender = request.POST.get('gender', '')
        email = request.POST.get('email', '').strip().lower()
        address = request.POST.get('address', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        form_data = {
            'firstName': firstname,
            'lastName': lastname,
            'phone': mobile,
            'gender': gender,
            'email': email,
            'address': address,
        }

        def register_error(message):
            messages.error(request, message)
            return render(
                request,
                'customer_register.html',
                {'form_data': form_data, 'today': date.today().strftime('%d %B %Y')},
            )

        if not all([firstname, lastname, mobile, gender, email, address, password]):
            return register_error('Please fill in all required fields.')

        if address and len(address) < 8:
            return register_error('Please enter a complete street address.')

        digits = ''.join(ch for ch in mobile if ch.isdigit())
        if not 10 <= len(digits) <= 15:
            return register_error('Please enter a valid mobile number (10 to 15 digits).')

        if password != confirm_password:
            return register_error('Passwords do not match.')

        if gender not in VALID_GENDERS:
            return register_error('Please select a valid gender.')

        try:
            validate_password(password)
        except ValidationError as error:
            for msg in error.messages:
                messages.error(request, msg)
            return render(
                request,
                'customer_register.html',
                {'form_data': form_data, 'today': date.today().strftime('%d %B %Y')},
            )

        try:
            User.objects.create(
                firstname=firstname,
                lastname=lastname,
                email=email,
                password=make_password(password),
                mobile=mobile,
                address=address,
                gender=gender,
                role='customer',
                is_active=True,
                is_verified=False,
            )
            messages.success(
                request,
                'Registration successful! Please sign in.'
            )
            return redirect('login')
        except IntegrityError:
            return register_error('Registration failed. Please try again.')

    return render(request, 'customer_register.html')


def vendor_register(request):
    """Standalone vendor registration with the full approval workflow."""
    if request.method == 'POST':
        firstname = request.POST.get('firstName', '').strip()
        lastname = request.POST.get('lastName', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('residentialAddress', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        business_name = request.POST.get('businessName', '').strip()
        business_type = request.POST.get('businessType', '').strip()
        business_type_other = request.POST.get('businessTypeOther', '').strip()
        if business_type == 'Other':
            business_type = business_type_other or 'Other'
        business_address = request.POST.get('businessAddress', '').strip()
        gst_number = request.POST.get('gstNumber', '').strip().upper()

        bank_name = request.POST.get('bankName', '').strip()
        bank_account_number = request.POST.get('bankAccountNumber', '').strip()
        ifsc_code = request.POST.get('ifscCode', '').strip().upper()

        form_data = {
            'firstName': firstname,
            'lastName': lastname,
            'email': email,
            'phone': phone,
            'residentialAddress': address,
            'businessName': business_name,
            'businessType': business_type,
            'businessTypeOther': business_type_other,
            'businessAddress': business_address,
            'gstNumber': gst_number,
            'bankName': bank_name,
            'bankAccountNumber': bank_account_number,
            'ifscCode': ifsc_code,
        }

        def vendor_error(message):
            messages.error(request, message)
            return render(
                request,
                'vendor_register.html',
                {'form_data': form_data, 'today': date.today().strftime('%d %B %Y')},
            )

        required_fields = [
            firstname, lastname, email, phone, address,
            business_name, business_type, business_address,
            bank_name, bank_account_number, ifsc_code,
        ]
        if not all(required_fields):
            return vendor_error('Please fill in all required fields.')

        if password != confirm_password:
            return vendor_error('Passwords do not match.')

        if User.objects.filter(email__iexact=email).exists():
            return vendor_error('An account with this email already exists.')

        digits = ''.join(ch for ch in phone if ch.isdigit())
        if not 10 <= len(digits) <= 15:
            return vendor_error('Please enter a valid phone number (10 to 15 digits).')

        if address and len(address) < 8:
            return vendor_error('Please enter a complete residential address.')

        if business_type == 'Other':
            if not business_type_other or len(business_type_other) < 3:
                return vendor_error('Please describe your business type.')

        account_digits = ''.join(ch for ch in bank_account_number if ch.isdigit())
        if not 9 <= len(account_digits) <= 18:
            return vendor_error('Please enter a valid bank account number (9 to 18 digits).')
        ifsc_match = re.match(r'^[A-Z]{4}0[A-Z0-9]{6}$', ifsc_code)
        if not ifsc_match:
            return vendor_error('Please enter a valid IFSC code (e.g. HDFC0001234).')
        if gst_number:
            if not re.match(r'^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]{1}$', gst_number):
                return vendor_error(
                    'Please enter a valid 15-character GST number (e.g. 22ABCDE1234F1Z5).'
                )
            if User.objects.filter(gst_number__iexact=gst_number).exists():
                return vendor_error('That GST number is already registered.')

        try:
            validate_password(password)
        except ValidationError as error:
            for msg in error.messages:
                messages.error(request, msg)
            return render(
                request,
                'vendor_register.html',
                {'form_data': form_data, 'today': date.today().strftime('%d %B %Y')},
            )

        try:
            User.objects.create(
                firstname=firstname,
                lastname=lastname,
                email=email,
                password=make_password(password),
                mobile=phone,
                address=address,
                role='vendor',
                business_name=business_name,
                business_type=business_type,
                business_address=business_address,
                gst_number=gst_number or None,
                bank_name=bank_name,
                bank_account_number=bank_account_number,
                ifsc_code=ifsc_code,
                vendor_status='Pending',
                is_active=True,
                is_verified=False,
            )
            messages.success(
                request,
                'Application submitted! Your vendor account is pending '
                'administrator approval.'
            )
            return redirect('login')
        except IntegrityError:
            return vendor_error('We could not submit your application. Please try again.')

    return render(request, 'vendor_register.html', {'today': date.today().strftime('%d %B %Y')})


def become_vendor(request):
    """Keep the old route alive and forward to the vendor registration page."""
    return redirect('vendor_register')


def _update_profile(request, user):
    """Apply the personal-details form. Returns True when saved."""
    firstname = request.POST.get('firstname', '').strip()
    lastname = request.POST.get('lastname', '').strip()
    mobile = request.POST.get('mobile', '').strip()
    address = request.POST.get('address', '').strip()
    gender = request.POST.get('gender', '')

    # Update the in-memory object so the form keeps the submitted values
    # even when validation fails.
    user.firstname = firstname
    user.lastname = lastname
    user.mobile = mobile
    user.address = address
    user.gender = gender

    errors = []

    if not firstname or not lastname:
        errors.append('Please enter your first and last name.')

    if not mobile:
        errors.append('Please enter your mobile number.')

    if gender not in VALID_GENDERS:
        errors.append('Please select a valid gender.')

    if user.role == 'vendor':
        user.business_name = request.POST.get('business_name', '').strip()
        user.business_type = request.POST.get('business_type', '').strip()
        user.business_address = request.POST.get(
            'business_address', ''
        ).strip()
        user.bank_name = request.POST.get('bank_name', '').strip()
        user.bank_account_number = request.POST.get(
            'bank_account_number', ''
        ).strip()
        user.ifsc_code = request.POST.get('ifsc_code', '').strip().upper()

        gst_number = request.POST.get('gst_number', '').strip().upper()
        if gst_number and User.objects.filter(
            gst_number__iexact=gst_number
        ).exclude(pk=user.pk).exists():
            errors.append('That GST number is already registered.')
        # An empty GST number must be NULL, otherwise the unique column
        # would reject the second vendor without one.
        user.gst_number = gst_number or None

    if errors:
        for error in errors:
            messages.error(request, error)
        return False

    user.save()
    request.session['user_name'] = user.firstname
    messages.success(request, 'Your profile has been updated.')
    return True


def _change_password(request, user):
    """Apply the change-password form. Returns True when saved."""
    current_password = request.POST.get('current_password', '')
    password = request.POST.get('password', '')
    confirm_password = request.POST.get('confirm_password', '')

    if not current_password or not password or not confirm_password:
        messages.error(request, 'Please fill in all password fields.')
        return False

    if not check_password(current_password, user.password):
        messages.error(request, 'Your current password is incorrect.')
        return False

    if password != confirm_password:
        messages.error(request, 'New passwords do not match.')
        return False

    try:
        validate_password(password, user=user)
    except ValidationError as error:
        for msg in error.messages:
            messages.error(request, msg)
        return False

    user.password = make_password(password)
    user.save(update_fields=['password', 'updated_at'])

    # API clients have to sign in again after a password change.
    user.auth_tokens.all().delete()

    messages.success(request, 'Your password has been updated.')
    return True


def profile(request):
    """View and update the signed-in user's own profile."""
    user_id = request.session.get('user_id')

    if not user_id:
        messages.error(request, 'Please sign in to continue.')
        return redirect('login')

    user = User.objects.filter(pk=user_id).first()

    if user is None:
        request.session.flush()
        messages.error(request, 'Please sign in again.')
        return redirect('login')

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'change_password':
            if _change_password(request, user):
                return redirect('profile')
        elif action == 'update_profile':
            if _update_profile(request, user):
                return redirect('profile')

    user_orders = (
        Order.objects.filter(user_id=user)
        .select_related('product_id')
        .order_by('-created_at')
    )
    order_count = user_orders.count()
    active_order_count = user_orders.exclude(
        order_status__in=['Delivered', 'Cancelled']
    ).count()

    profile_context = {
        'profile_user': user,
        'bank_account_plain': decrypt_text(user.bank_account_number)
        if user.bank_account_number else '',
        'orders': user_orders,
        'order_count': order_count,
        'active_order_count': active_order_count,
    }
    return render(request, 'profile.html', profile_context)


def password_reset(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()

        if not email:
            messages.error(request, 'Please enter your email address.')
            return render(request, 'password_reset_form.html')

        user = User.objects.filter(email__iexact=email, is_active=True).first()

        # Only send a link when the account exists, but always show the same
        # result so the form cannot be used to discover registered emails.
        request.session.pop('dev_password_reset_url', None)
        if user is not None:
            uidb64 = build_password_reset_uid(user)
            token = password_reset_token.make_token(user)
            reset_url = request.build_absolute_uri(
                reverse(
                    'password_reset_confirm',
                    kwargs={'uidb64': uidb64, 'token': token},
                )
            )

            send_mail(
                subject='Reset your ShopZen password',
                message=(
                    f'Hi {user.firstname},\n\n'
                    'We received a request to reset the password for your '
                    'ShopZen account.\n\n'
                    'Choose a new password here:\n{reset_url}\n\n'
                    'If you did not request this, you can safely ignore this '
                    'email.\n\n'
                    '- ShopZen'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            # Makes the reset link easy to test while developing.
            if settings.DEBUG:
                request.session['dev_password_reset_url'] = reset_url

        messages.success(
            request,
            'If an account exists for that email, a reset link has been sent.'
        )
        return redirect('password_reset_done')

    return render(request, 'password_reset_form.html')


def password_reset_done(request):
    dev_reset_url = (
        request.session.pop('dev_password_reset_url', None)
        if settings.DEBUG
        else None
    )
    return render(
        request,
        'password_reset_done.html',
        {'dev_reset_url': dev_reset_url},
    )


def password_reset_confirm(request, uidb64, token):
    user = get_user_from_uidb64(uidb64)

    valid_link = (
        user is not None
        and user.is_active
        and password_reset_token.check_token(user, token)
    )

    if not valid_link:
        return render(
            request,
            'password_reset_confirm.html',
            {'validlink': False},
        )

    if request.method == 'POST':
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirmPassword', '')

        if not password or not confirm_password:
            messages.error(
                request, 'Please enter and confirm your new password.'
            )
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        else:
            try:
                validate_password(password, user=user)
            except ValidationError as error:
                for msg in error.messages:
                    messages.error(request, msg)
            else:
                user.password = make_password(password)
                user.save(update_fields=['password', 'updated_at'])
                user.auth_tokens.all().delete()
                messages.success(
                    request, 'Your password has been reset. You can now sign in.'
                )
                return redirect('password_reset_complete')
    return render(
        request,
        'password_reset_confirm.html',
        {'validlink': True, 'uidb64': uidb64, 'token': token},
    )


def password_reset_complete(request):
    return render(request, 'password_reset_complete.html')


def help(request):
    """Help and support page."""
    return render(request, 'help.html')


# Admin dashboard functions
@role_required('administrator')
def admin_dashboard(request):
    """Admin dashboard view."""
    context = _admin_stats()
    search_query = request.GET.get('q', '').strip()
    search_counts = {
        'users': 0,
        'vendors': 0,
        'products': 0,
        'orders': 0,
        'payments': 0,
    }
    if search_query:
        search_counts['users'] = User.objects.filter(
            Q(role='customer'),
            Q(firstname__icontains=search_query)
            | Q(lastname__icontains=search_query)
            | Q(email__icontains=search_query),
        ).count()
        search_counts['vendors'] = User.objects.filter(
            Q(role='vendor'),
            Q(firstname__icontains=search_query)
            | Q(business_name__icontains=search_query)
            | Q(email__icontains=search_query),
        ).count()
        search_counts['products'] = Product.objects.filter(
            Q(product_name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(product_type__icontains=search_query),
        ).count()
        search_counts['orders'] = Order.objects.filter(
            Q(product_name__icontains=search_query)
        ).count()
        search_counts['payments'] = Payment.objects.filter(
            Q(status__icontains=search_query) | Q(utr_no__icontains=search_query),
        ).count()

    user_id = request.session.get('user_id')
    context.update({
        'user': User.objects.filter(id=user_id).first() if user_id else None,
        'active': 'overview',
        'search_query': search_query,
        'search_counts': search_counts,
    })
    return render(request, 'admin_dashboard.html', context)


@role_required('administrator')
def admin_customers(request):
    """Admin customers management view."""
    search_query = request.GET.get('q', '').strip()
    users = User.objects.filter(role='customer')
    if search_query:
        users = users.filter(
            Q(firstname__icontains=search_query)
            | Q(lastname__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(mobile__icontains=search_query)
        )
    users = users.order_by('-date_joined')
    context = _admin_stats()
    context.update({
        'recent_users': users,
        'search_query': search_query,
        'active': 'customers',
    })
    return render(request, 'admin_customers.html', context)


@role_required('administrator')
def admin_vendors(request):
    """Admin vendors management view."""
    search_query = request.GET.get('q', '').strip()
    pending_vendors = User.objects.filter(role='vendor', vendor_status='Pending')
    all_vendors = User.objects.filter(role='vendor')
    if search_query:
        pending_vendors = pending_vendors.filter(
            Q(firstname__icontains=search_query)
            | Q(lastname__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(business_name__icontains=search_query)
        )
        all_vendors = all_vendors.filter(
            Q(firstname__icontains=search_query)
            | Q(lastname__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(business_name__icontains=search_query)
        )
    pending_vendors = pending_vendors.order_by('-date_joined')
    all_vendors = all_vendors.order_by('-date_joined')
    context = _admin_stats()
    context.update({
        'pending_vendors': pending_vendors,
        'all_vendors': all_vendors,
        'search_query': search_query,
        'active': 'vendors',
    })
    return render(request, 'admin_vendors.html', context)


@role_required('administrator')
def admin_catalogue(request):
    """Admin catalogue management view."""
    search_query = request.GET.get('q', '').strip()
    products = Product.objects.all().select_related('user')
    if search_query:
        products = products.filter(
            Q(product_name__icontains=search_query)
            | Q(brand__icontains=search_query)
            | Q(product_type__icontains=search_query)
        )
    products = products.order_by('-created_at')
    context = _admin_stats()
    context.update({
        'recent_products': products,
        'search_query': search_query,
        'active': 'catalogue',
    })
    return render(request, 'admin_catalogue.html', context)


def _attach_order_payment_info(orders):
    """Attach the best-available payment record to each order for display.

    Checkout stores one Payment row against the first order line in a cart, so
    sibling lines resolve payment details via the shared cart_id/user pair.
    """
    orders = list(orders)
    if not orders:
        return orders

    cart_keys = {
        (order.cart_id, order.user_id_id)
        for order in orders
        if getattr(order, 'cart_id', None)
    }

    payment_map = {}
    if cart_keys:
        cart_ids = {cart_id for cart_id, _ in cart_keys}
        user_ids = {user_id for _, user_id in cart_keys}
        for payment in (
            Payment.objects.filter(user_id__in=user_ids, order__cart_id__in=cart_ids)
            .select_related('order')
            .order_by('-created_at', '-id')
        ):
            key = (payment.order.cart_id, payment.user_id)
            payment_map.setdefault(key, payment)

    direct_payments = {}
    for payment in (
        Payment.objects.filter(order_id__in=[order.order_id for order in orders])
        .order_by('-created_at', '-id')
    ):
        direct_payments.setdefault(payment.order_id, payment)

    for order in orders:
        payment = direct_payments.get(order.order_id)
        if payment is None and getattr(order, 'cart_id', None):
            payment = payment_map.get((order.cart_id, order.user_id_id))
        order.payment_info = payment

    return orders


@role_required('administrator')
def admin_orders(request):
    """Admin orders management view (read-only monitoring)."""
    search_query = request.GET.get('q', '').strip()
    orders = Order.objects.all().select_related('user_id', 'product_id')
    if search_query:
        order_q = (
            Q(product_name__icontains=search_query)
            | Q(order_status__icontains=search_query)
            | Q(tracking_number__icontains=search_query)
            | Q(user_id__firstname__icontains=search_query)
            | Q(user_id__lastname__icontains=search_query)
            | Q(user_id__email__icontains=search_query)
        )
        if search_query.isdigit():
            order_q |= Q(order_id=int(search_query))
        orders = orders.filter(order_q)
    orders = _attach_order_payment_info(orders.order_by('-created_at'))
    context = _admin_stats()
    context.update({
        'recent_orders': orders,
        'search_query': search_query,
        'active': 'orders',
    })
    return render(request, 'admin_orders.html', context)


@role_required('administrator')
def admin_payments(request):
    """Admin payments management view."""
    search_query = request.GET.get('q', '').strip()
    payments = Payment.objects.all().select_related('order', 'user')
    if search_query:
        payment_q = (
            Q(status__icontains=search_query)
            | Q(payment_type__icontains=search_query)
            | Q(utr_no__icontains=search_query)
            | Q(user__email__icontains=search_query)
        )
        if search_query.isdigit():
            payment_q |= Q(id=int(search_query))
        payments = payments.filter(payment_q)
    payments = payments.order_by('-created_at')
    context = _admin_stats()
    context.update({
        'recent_payments': payments,
        'search_query': search_query,
        'active': 'payments',
    })
    return render(request, 'admin_payments.html', context)


@role_required('administrator')
def admin_audit(request):
    """Admin audit view."""
    search_query = request.GET.get('q', '').strip()
    users = User.objects.all()
    if search_query:
        users = users.filter(
            Q(firstname__icontains=search_query)
            | Q(lastname__icontains=search_query)
            | Q(email__icontains=search_query)
        )
    users = users.order_by('-date_joined')
    context = _admin_stats()
    context.update({
        'recent_users': users,
        'search_query': search_query,
        'active': 'audit',
    })
    return render(request, 'admin_audit.html', context)


def admin_category_management(request):
    """Admin category management view."""
    return render(request, 'dashboards/admin/category_management.html')


def admin_reports(request):
    """Admin reports and analytics view."""
    return render(request, 'dashboards/admin/reports.html')


def admin_settings(request):
    """Admin website settings view."""
    return render(request, 'dashboards/admin/settings.html')


@role_required('administrator')
def approve_vendor(request, user_id):
    """Approve a vendor application."""
    vendor = User.objects.filter(id=user_id).first()
    if vendor:
        vendor.vendor_status = 'Approved'
        vendor.save()
        messages.success(request, f'Vendor {vendor.firstname} has been approved.')
    return redirect('admin_vendors')


@role_required('administrator')
def reject_vendor(request, user_id):
    """Reject a vendor application."""
    vendor = User.objects.filter(id=user_id).first()
    if vendor:
        vendor.vendor_status = 'Rejected'
        vendor.save()
        messages.error(request, f'Vendor {vendor.firstname} has been rejected.')
    return redirect('admin_vendors')