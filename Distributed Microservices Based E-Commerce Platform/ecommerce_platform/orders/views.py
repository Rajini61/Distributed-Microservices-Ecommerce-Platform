import json
import re
import secrets
from datetime import datetime, timezone as dt_timezone
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape

from orders.emails import (
    attach_inline_image,
    build_order_confirmation_email,
    build_vendor_order_notification,
)
from orders.models import Order
from payments.gateway import (
    GatewayError,
    create_order as create_gateway_order,
    fetch_payment,
    is_configured as gateway_configured,
    public_key_id,
    verify_signature,
)
from payments.methods import (
    BANKS,
    PAYMENT_METHODS,
    UPI_APPS,
    WALLETS,
    get_method,
    method_label,
)
from payments.models import Payment
from products.models import Product
from users.models import User


def _session_user(request):
    """Return the user stored in the custom session-based login."""
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    return User.objects.filter(id=user_id, is_active=True).first()


def orders(request):
    return render(request, 'orders.html')


def cart_page(request):
    """Public cart page. Rendering is client-side; cart lives in localStorage."""
    return render(request, 'cart.html')


def _slugify(value):
    value = str(value or '').lower()
    value = re.sub(r'[^a-z0-9]+', '-', value)
    return value.strip('-')


def _parse_cart_id(raw_id):
    """Return (product_id, variant) from a cart item id."""
    match = re.match(r'^(\d+)(?::(.*))?$', str(raw_id or '').strip())
    if not match:
        return None, ''
    return int(match.group(1)), (match.group(2) or '').strip()


def _resolve_product(item):
    """
    Resolve a localStorage cart entry back to a Product.

    Supports both id schemes used across the storefront:
    - numeric product ids (listing and detail pages), optionally with a
      variant suffix like "4:M / Navy"
    - slugified names (home page cart), matched against product names
    """
    raw_id = item.get('id', '')
    product_id, variant = _parse_cart_id(raw_id)

    if product_id is not None:
        product = Product.objects.filter(id=product_id).first()
        if product:
            return product, variant

    slug = _slugify(item.get('name'))
    if slug:
        for product in Product.objects.all():
            if _slugify(product.product_name) == slug:
                return product, variant
    return None, variant


def _send_order_confirmation(user, ordered_items, order_ids, address, phone, payment_method, total, payment_status='Pending'):
    """Email the customer their order confirmation with product details.

    Returns True when the message was handed to the mail backend, False when
    it could not be sent (the order itself is never blocked by email errors).
    """
    order_date = ''
    if ordered_items:
        created_at = ordered_items[0]['order'].created_at
        order_date = created_at.strftime('%d %b %Y, %I:%M %p')

    payload = build_order_confirmation_email(
        user=user,
        entries=ordered_items,
        order_ids=order_ids,
        address=address,
        phone=phone,
        payment_method=payment_method,
        payment_status=payment_status,
        total=total,
        order_date=order_date,
    )

    try:
        email = EmailMultiAlternatives(
            subject=payload['subject'],
            body=payload['text'],
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[user.email],
        )
        email.attach_alternative(payload['html'], 'text/html')
        for cid, path in payload['attachments']:
            attach_inline_image(email, cid, path)
        return email.send(fail_silently=True) > 0
    except Exception:
        return False


def _luhn_valid(number):
    """Standard Luhn check used by the card networks."""
    digits = [int(digit) for digit in number if digit.isdigit()]
    if len(digits) < 12:
        return False
    checksum = 0
    parity = len(digits) % 2
    for index, digit in enumerate(digits):
        if index % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def _validate_payment_details(method, data):
    """Validate the fields that belong to the chosen payment method.

    Returns (payment_type, method_detail, errors). Card numbers, CVV codes and
    UPI PINs are checked here and then thrown away - they are never stored.
    """
    errors = []
    value = method['value']
    detail = ''

    if value == 'cod':
        return method['type'], '', errors

    if value == 'upi':
        upi_app = (data.get('upi_app') or '').strip()
        upi_id = (data.get('upi_id') or '').strip()
        if not upi_app:
            errors.append('Please choose the UPI app you want to pay with.')
        elif upi_app not in UPI_APPS:
            errors.append('Please choose a valid UPI app.')
        else:
            detail = upi_app
            if upi_app == 'Other UPI apps' and not upi_id:
                errors.append('Please enter your UPI ID to continue.')
        if upi_id and not re.match(r'^[\w.\-]{2,}@[a-zA-Z]{2,}$', upi_id):
            errors.append('Please enter a valid UPI ID (for example name@bank).')
        return method['type'], detail, errors

    if value in ('credit_card', 'debit_card'):
        cardholder = (data.get('cardholder_name') or '').strip()
        card_number = re.sub(r'[\s-]', '', data.get('card_number') or '')
        expiry = (data.get('card_expiry') or '').strip()
        cvv = (data.get('card_cvv') or '').strip()

        if not cardholder:
            errors.append('Please enter the name printed on the card.')
        if not card_number:
            errors.append('Please enter your card number.')
        elif not card_number.isdigit() or not 13 <= len(card_number) <= 19:
            errors.append('Please enter a valid card number.')
        elif not _luhn_valid(card_number):
            errors.append('That card number does not look valid. Please check it and try again.')
        if not re.match(r'^(0[1-9]|1[0-2])\s?/\s?\d{2}$', expiry):
            errors.append('Please enter the expiry date as MM/YY.')
        else:
            month, year = re.split(r'\s?/\s?', expiry)
            expiry_date = datetime(int(year) + 2000, int(month), 1, tzinfo=dt_timezone.utc)
            if expiry_date <= timezone.now():
                errors.append('That card has expired. Please use a different card.')
        if not re.match(r'^\d{3,4}$', cvv):
            errors.append('Please enter the CVV printed on the card.')
        return method['type'], detail, errors

    if value == 'netbanking':
        bank = (data.get('bank_name') or '').strip()
        if not bank:
            errors.append('Please choose your bank.')
        elif bank not in BANKS:
            errors.append('Please choose a valid bank.')
        else:
            detail = bank
        return method['type'], detail, errors

    if value == 'wallet':
        wallet = (data.get('wallet_name') or '').strip()
        if not wallet:
            errors.append('Please choose a wallet.')
        elif wallet not in WALLETS:
            errors.append('Please choose a valid wallet.')
        else:
            detail = wallet
        return method['type'], detail, errors

    errors.append('Please choose a valid payment method.')
    return method['type'], '', errors


def _checkout_token(request):
    """A stable token for this checkout attempt (prevents duplicate orders).

    The token is stored as ``Order.cart_id``, so it has to stay inside the
    integer range of that column.
    """
    token = request.session.get('checkout_token')
    if not token:
        token = secrets.randbelow(1_500_000_000) + 1
        request.session['checkout_token'] = token
    return token


def _checkout_context(user, errors=None, first_name='', last_name='', phone='',
                       address='', method='cod', cart_json='', token=None):
    return {
        'user': user,
        'errors': errors or [],
        'form_first_name': first_name or user.firstname,
        'form_last_name': last_name or user.lastname,
        'form_phone': phone or user.mobile,
        'form_address': address or user.address,
        'form_payment': method,
        'cart_json': cart_json,
        'checkout_token': token,
        'payment_methods': PAYMENT_METHODS,
        'upi_apps': UPI_APPS,
        'banks': BANKS,
        'wallets': WALLETS,
        'gateway_available': gateway_configured(),
        'razorpay_key_id': public_key_id() if gateway_configured() else '',
    }


def _send_vendor_order_notification(vendor, customer_name, entries, order_ids,
                                    address, phone, payment_label, total,
                                    payment_status='Pending', customer=None):
    """Email a vendor about a new order for one of their products."""
    if vendor is None or not vendor.email:
        return False

    order_date = ''
    if entries:
        created_at = entries[0]['order'].created_at
        order_date = created_at.strftime('%d %b %Y, %I:%M %p')

    payload = build_vendor_order_notification(
        vendor=vendor,
        customer=customer or vendor,
        entries=entries,
        order_ids=order_ids,
        address=address,
        phone=phone,
        payment_method=payment_label,
        payment_status=payment_status,
        total=total,
        order_date=order_date,
    )

    try:
        email = EmailMultiAlternatives(
            subject=payload['subject'],
            body=payload['text'],
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[vendor.email],
        )
        email.attach_alternative(payload['html'], 'text/html')
        for cid, path in payload['attachments']:
            attach_inline_image(email, cid, path)
        return email.send(fail_silently=True) > 0
    except Exception:
        return False


def _notify_vendors(user, ordered_items, order_ids, address, phone,
                    payment_label, total, payment_status='Pending'):
    """Notify every vendor whose product was part of this order."""
    grouped = {}
    for entry in ordered_items:
        vendor = entry['order'].product_id.user
        if vendor is None or vendor.id == user.id:
            continue
        grouped.setdefault(vendor.id, []).append(entry)

    for vendor_id, entries in grouped.items():
        vendor = User.objects.filter(id=vendor_id).first()
        _send_vendor_order_notification(
            vendor=vendor,
            customer_name='%s %s' % (user.firstname, user.lastname),
            entries=entries,
            order_ids=order_ids,
            address=address,
            phone=phone,
            payment_label=payment_label,
            total=total,
            payment_status=payment_status,
            customer=user,
        )


def _payment_for_orders(user, orders, method, method_detail, total):
    """Create (or reuse) the payment record for these orders.

    One payment row is attached to the first order line, which keeps the
    existing four table structure intact.
    """
    order = orders[0]
    amount = Decimal(str(total)).quantize(Decimal('0.01'))
    bank_name = method_detail if method['value'] == 'netbanking' else ''

    payment = Payment.objects.filter(order=order, user=user).first()
    if payment is None:
        return Payment.objects.create(
            user=user,
            order=order,
            payment_type=method['type'],
            status='Pending',
            method_detail=method_detail,
            bank_name=bank_name,
            amount=amount,
            gateway='razorpay' if method['gateway'] else '',
        )

    payment.payment_type = method['type']
    payment.method_detail = method_detail
    payment.bank_name = bank_name
    payment.amount = amount
    if payment.status != 'Success':
        payment.status = 'Pending'
    payment.save(update_fields=[
        'payment_type', 'method_detail', 'bank_name', 'amount', 'status',
    ])
    return payment


def checkout(request):
    """Show the checkout page and place the order for the signed-in customer."""
    user_id = request.session.get('user_id')
    if not user_id:
        request.session['post_login_next'] = '/checkout/'
        messages.info(request, 'Please sign in to complete your checkout.')
        return redirect('login')

    user = get_object_or_404(User, id=user_id, is_active=True)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    token = _checkout_token(request)

    if request.method == 'POST':
        raw_cart = request.POST.get('cart', '[]')
        try:
            items = json.loads(raw_cart)
        except (TypeError, json.JSONDecodeError):
            items = None

        # Contact and delivery details
        first_name = request.POST.get('first_name', user.firstname).strip()
        last_name = request.POST.get('last_name', user.lastname).strip()
        phone = request.POST.get('phone', user.mobile).strip()
        address = request.POST.get('address', user.address).strip()
        # Cash on Delivery is the only supported checkout payment method.
        method_value = 'cod'
        method = get_method(method_value)

        errors = []
        if not items:
            errors.append('Your cart is empty. Add some products before checking out.')
        if not first_name or not last_name:
            errors.append('Please provide your first and last name.')
        if not phone:
            errors.append('Please provide a contact phone number.')
        if not address:
            errors.append('Please provide a delivery address.')

        method_detail = ''
        if method is None:
            errors.append('Please choose a valid payment method.')
        else:
            _payment_type, method_detail, method_errors = _validate_payment_details(
                method, request.POST
            )
            errors.extend(method_errors)
            if method['gateway'] and not gateway_configured():
                errors.append(
                    'Online payments are not available yet because the payment '
                    'gateway is not configured. Please choose Cash on Delivery.'
                )

        if errors:
            if is_ajax:
                return JsonResponse({'status': 'error', 'errors': errors}, status=400)
            return render(
                request,
                'checkout.html',
                _checkout_context(
                    user, errors, first_name, last_name, phone, address,
                    'cod', raw_cart, token=token,
                ),
                status=400,
            )

        # Validate and create orders atomically.
        try:
            with transaction.atomic():
                cart_id = token
                existing_orders = list(
                    Order.objects.filter(cart_id=cart_id, user_id=user)
                    .select_related('product_id')
                    .order_by('order_id')
                )

                if existing_orders:
                    # This checkout was already placed (a retry), so reuse the
                    # orders instead of creating duplicates.
                    order_ids = [order.order_id for order in existing_orders]
                    ordered_items = [
                        {
                            'order': order,
                            'quantity': order.quantity,
                            'price': float(order.product_id.price),
                            'variant': '',
                        }
                        for order in existing_orders
                    ]
                else:
                    order_ids = []
                    ordered_items = []
                    for item in items:
                        product, variant = _resolve_product(item)
                        if not product:
                            raise ValueError(
                                'One of the products in your cart no longer exists. '
                                'Please clear your cart and try again.'
                            )
                        if not product.is_active:
                            raise ValueError(
                                '%s is no longer available.' % product.product_name
                            )
                        qty = int(item.get('qty', 1) or 1)
                        if qty < 1:
                            qty = 1
                        product = Product.objects.select_for_update().select_related().get(id=product.id)
                        if product.quantity < qty:
                            raise ValueError(
                                'Not enough stock for %s. Only %d left.' % (
                                    product.product_name, product.quantity,
                                )
                            )

                        variant_bits = []
                        if variant:
                            for part in variant.split('/'):
                                part = part.strip()
                                if part:
                                    variant_bits.append(part)

                        unit_price = float(product.price)
                        order = Order.objects.create(
                            product_id=product,
                            user_id=user,
                            order_status='Pending',
                            quantity=qty,
                            product_name=product.product_name,
                            about='Variant: ' + ' / '.join(variant_bits) if variant_bits else '',
                            cart_id=cart_id,
                            cart_status='Completed',
                        )
                        order_ids.append(order.order_id)
                        ordered_items.append({
                            'order': order,
                            'quantity': qty,
                            'price': unit_price,
                            'variant': variant,
                        })
                        product.quantity -= qty
                        product.save(update_fields=['quantity', 'updated_at'])

                order_total = sum(
                    entry['price'] * entry['quantity'] for entry in ordered_items
                )
                request.session['last_order_cart_id'] = cart_id
                request.session['last_order_ids'] = order_ids

                payment = _payment_for_orders(
                    user=user,
                    orders=[entry['order'] for entry in ordered_items],
                    method=method,
                    method_detail=method_detail,
                    total=order_total,
                )
        except ValueError as error:
            errors = [str(error)]
            if is_ajax:
                return JsonResponse({'status': 'error', 'errors': errors}, status=400)
            return render(
                request,
                'checkout.html',
                _checkout_context(
                    user, errors, first_name, last_name, phone, address,
                    'cod', raw_cart, token=token,
                ),
                status=400,
            )

        payment_label = method_label(method_value)

        if not method['gateway']:
            # Cash on delivery: the payment stays pending until it is collected.
            # Send the confirmation after the order is committed so an email
            # problem can never roll the purchase back.
            _send_order_confirmation(
                user=user,
                ordered_items=ordered_items,
                order_ids=order_ids,
                address=address,
                phone=phone,
                payment_method=payment_label,
                total=order_total,
            )
            _notify_vendors(
                user=user,
                ordered_items=ordered_items,
                order_ids=order_ids,
                address=address,
                phone=phone,
                payment_label=payment_label,
                total=order_total,
            )

            if is_ajax:
                return JsonResponse({
                    'status': 'ok',
                    'redirect': reverse('checkout_complete'),
                })
            return redirect('checkout_complete')

        # Online payment: create the order on the gateway and let the browser
        # open the gateway checkout. The order is only confirmed once the
        # payment has been verified on the server.
        try:
            gateway_order = create_gateway_order(
                amount=order_total,
                receipt='shopzen-%s' % cart_id,
                notes={
                    'order_id': ', '.join('#%s' % oid for oid in order_ids),
                    'customer': '%s %s' % (user.firstname, user.lastname),
                    'payment_method': payment_label,
                },
            )
        except GatewayError as error:
            payment.status = 'Failed'
            payment.save(update_fields=['status'])
            errors = [str(error)]
            if is_ajax:
                return JsonResponse({'status': 'error', 'errors': errors}, status=400)
            return render(
                request,
                'checkout.html',
                _checkout_context(
                    user, errors, first_name, last_name, phone, address,
                    'cod', raw_cart, token=token,
                ),
                status=400,
            )

        payment.gateway = 'razorpay'
        payment.gateway_order_id = gateway_order['id']
        payment.save(update_fields=['gateway', 'gateway_order_id'])

        payload = {
            'status': 'ok',
            'gateway': 'razorpay',
            'key_id': public_key_id(),
            'gateway_order_id': gateway_order['id'],
            'amount': gateway_order['amount'],
            'currency': gateway_order['currency'],
            'payment_ref': payment.id,
            'order_ref': cart_id,
            'redirect': reverse('checkout_complete'),
        }

        if is_ajax:
            return JsonResponse(payload)

        # Without JavaScript an online payment cannot be completed.
        return render(
            request,
            'checkout.html',
            _checkout_context(
                user,
                ['Please enable JavaScript to complete an online payment.'],
                first_name, last_name, phone, address, method_value, raw_cart,
                token=token,
            ),
            status=400,
        )

    return render(request, 'checkout.html', _checkout_context(user, token=token))


def checkout_payment_verify(request):
    """Verify a gateway payment on the server before marking it successful."""
    if request.method != 'POST':
        return redirect('checkout')

    user = _session_user(request)
    if user is None:
        return JsonResponse(
            {'status': 'error', 'message': 'Please sign in to continue.'},
            status=401,
        )

    payment_id = request.POST.get('payment_ref')
    gateway_order_id = request.POST.get('razorpay_order_id') or ''
    gateway_payment_id = request.POST.get('razorpay_payment_id') or ''
    signature = request.POST.get('razorpay_signature') or ''

    payment = Payment.objects.filter(id=payment_id, user=user).select_related('order').first()
    if payment is None:
        return JsonResponse(
            {'status': 'error', 'message': 'We could not find that payment.'},
            status=404,
        )

    if payment.status == 'Success':
        # Already verified, do not create a second confirmation.
        return JsonResponse({
            'status': 'ok',
            'redirect': reverse('checkout_complete'),
        })

    if not gateway_configured():
        return JsonResponse(
            {'status': 'error', 'message': 'The payment gateway is not configured.'},
            status=400,
        )

    if payment.gateway_order_id and gateway_order_id != payment.gateway_order_id:
        payment.status = 'Failed'
        payment.save(update_fields=['status'])
        return JsonResponse(
            {'status': 'error', 'message': 'This payment does not match the order that was created.'},
            status=400,
        )

    if not verify_signature(gateway_order_id, gateway_payment_id, signature):
        payment.status = 'Failed'
        payment.save(update_fields=['status'])
        return JsonResponse(
            {
                'status': 'error',
                'message': 'We could not verify the payment. If money was debited '
                           'it will be returned to your account.',
            },
            status=400,
        )

    # Second check with the gateway itself when it can be reached.
    gateway_payment = fetch_payment(gateway_payment_id)
    if gateway_payment and gateway_payment.get('status') not in (
        None, 'captured', 'authorized'
    ):
        payment.status = 'Failed'
        payment.save(update_fields=['status'])
        return JsonResponse(
            {'status': 'error', 'message': 'The payment was not completed. Please try again.'},
            status=400,
        )

    payment.status = 'Success'
    payment.utr_no = gateway_payment_id
    payment.save(update_fields=['status', 'utr_no'])

    orders = list(
        Order.objects.filter(cart_id=payment.order.cart_id, user_id=user)
        .select_related('product_id')
        .order_by('order_id')
    )
    for order in orders:
        order.order_status = 'Processing'
        order.save(update_fields=['order_status', 'updated_at'])

    ordered_items = [
        {
            'order': order,
            'quantity': order.quantity,
            'price': float(order.product_id.price),
            'variant': '',
        }
        for order in orders
    ]
    total = sum(entry['price'] * entry['quantity'] for entry in ordered_items)
    payment_label = payment.method_detail or payment.get_payment_type_display()

    _send_order_confirmation(
        user=user,
        ordered_items=ordered_items,
        order_ids=[order.order_id for order in orders],
        address=user.address,
        phone=user.mobile,
        payment_method=payment_label,
        total=total,
    )
    _notify_vendors(
        user=user,
        ordered_items=ordered_items,
        order_ids=[order.order_id for order in orders],
        address=user.address,
        phone=user.mobile,
        payment_label=payment_label,
        total=total,
    )

    return JsonResponse({
        'status': 'ok',
        'redirect': reverse('checkout_complete'),
    })


def checkout_payment_failed(request):
    """Mark a gateway payment as failed when the customer cancels it."""
    if request.method != 'POST':
        return redirect('checkout')

    user = _session_user(request)
    if user is None:
        return JsonResponse({'status': 'error', 'message': 'Please sign in to continue.'}, status=401)

    payment_id = request.POST.get('payment_ref')
    payment = Payment.objects.filter(id=payment_id, user=user).first()
    if payment is None:
        return JsonResponse({'status': 'error', 'message': 'We could not find that payment.'}, status=404)

    if payment.status != 'Success':
        payment.status = 'Failed'
        payment.save(update_fields=['status'])

    return JsonResponse({'status': 'ok'})


def checkout_complete(request):
    """Order confirmation. Clears the stored cart client-side."""
    cart_id = request.session.pop('last_order_cart_id', None)
    order_ids = request.session.pop('last_order_ids', None)
    user_id = request.session.get('user_id')

    orders_list = []
    if cart_id:
        orders_list = list(
            Order.objects.filter(cart_id=cart_id, user_id=user_id)
            .select_related('product_id')
            .order_by('order_id')
        )

    subtotal = sum(
        (order.product_id.price * order.quantity) for order in orders_list
    ) if orders_list else 0

    return render(request, 'checkout_complete.html', {
        'orders': orders_list,
        'subtotal': subtotal,
        'cart_id': cart_id,
    })


def order_tracking(request):
    """Customer order list with live tracking status for every order."""
    user_id = request.session.get('user_id')
    if not user_id:
        request.session['post_login_next'] = '/orders/'
        messages.info(request, 'Please sign in to track your orders.')
        return redirect('login')

    user = User.objects.filter(id=user_id, is_active=True).first()
    if user is None:
        messages.info(request, 'Please sign in to track your orders.')
        return redirect('login')

    orders_list = (
        Order.objects.filter(user_id=user)
        .select_related('product_id')
        .order_by('-created_at')
    )

    return render(request, 'order_tracking.html', {
        'orders': orders_list,
    })


def order_detail(request, order_id):
    """Tracking detail for a single order."""
    user_id = request.session.get('user_id')
    if not user_id:
        request.session['post_login_next'] = '/orders/%s/' % order_id
        messages.info(request, 'Please sign in to view your order.')
        return redirect('login')

    order = get_object_or_404(
        Order.objects.select_related('product_id', 'user_id'),
        order_id=order_id,
    )

    # Customers may only open their own orders; staff can open any order.
    if request.session.get('user_role') == 'customer' and order.user_id_id != user_id:
        raise Http404('Order not found')

    return render(request, 'order_detail.html', {
        'order': order,
        'line_total': order.product_id.price * order.quantity,
        'cancel_reasons': Order.CANCEL_REASONS,
        'other_reason': Order.OTHER_REASON,
    })


def _restore_stock(order):
    """Return the ordered quantity to the product stock."""
    product = order.product_id
    product.quantity = product.quantity + order.quantity
    product.save(update_fields=['quantity', 'updated_at'])


def _cancel_refund_notice(order):
    """Handle the refund side of a cancellation using the existing payments.

    Returns (message, refund_started). The payment records are updated with
    the project's own 'Refunded' status, but the message never claims that the
    money has already reached the customer.
    """
    payments = list(order.payments.all())

    paid = [
        payment for payment in payments
        if payment.status == 'Success' and payment.payment_type != 'COD'
    ]
    if paid:
        total = sum((payment.amount for payment in paid), Decimal('0'))
        for payment in paid:
            payment.status = 'Refunded'
            payment.save(update_fields=['status'])
        return (
            'A refund of %s%s has been initiated to your original payment '
            'method and usually reaches you within 5-7 business days.'
            % (getattr(settings, 'CURRENCY_SYMBOL', '$'),
               total.quantize(Decimal('0.01')))
        ), True

    if any(payment.status == 'Pending' for payment in payments):
        return (
            'Your pending payment was never completed, so it has been voided '
            'and no refund is due.'
        ), False

    return (
        'No payment was captured for this order, so no refund is required.',
        False,
    )


def _cancel_reason_from_request(request):
    """Validate the cancellation reason sent by the customer.

    Returns (reason, error). Exactly one of them is set.
    """
    reason = request.POST.get('reason', '').strip()
    other_reason = request.POST.get('other_reason', '').strip()

    valid_reasons = [value for value, _ in Order.CANCEL_REASONS]
    if not reason:
        return '', 'Please select a reason for cancelling this order.'
    if reason not in valid_reasons:
        return '', 'Please select a valid cancellation reason.'
    if reason == Order.OTHER_REASON:
        if len(other_reason) < 3:
            return '', 'Please enter the reason for cancelling this order.'
        return other_reason[:255], ''
    return reason, ''


def order_service_request(request, order_id):
    """Customer actions: cancel an order, or request an exchange / return."""
    if request.method != 'POST':
        return redirect('home')

    user = _session_user(request)
    if user is None:
        messages.error(request, 'Please sign in to continue.')
        return redirect('login')

    order = get_object_or_404(
        Order.objects.select_related('product_id'),
        order_id=order_id,
    )

    if order.user_id_id != user.id:
        raise Http404('Order not found')

    action = request.POST.get('request_type', '').strip().lower()
    note = request.POST.get('note', '').strip()[:500]

    if action == 'cancel':
        if order.order_status == 'Cancelled':
            messages.error(request, 'This order has already been cancelled.')
            return redirect('order_detail', order_id=order.order_id)
        if order.order_status == 'Delivered':
            messages.error(
                request,
                'Delivered orders cannot be cancelled. You can request a '
                'return instead.',
            )
            return redirect('order_detail', order_id=order.order_id)
        if not order.can_cancel:
            messages.error(
                request,
                'This order has already shipped, so it can no longer be '
                'cancelled. You can request a return instead.',
            )
            return redirect('order_detail', order_id=order.order_id)

        reason, error = _cancel_reason_from_request(request)
        if error:
            messages.error(request, error)
            return redirect('order_detail', order_id=order.order_id)

        order.order_status = 'Cancelled'
        order.cart_status = 'Cancelled'
        order.cancel_reason = reason
        order.cancelled_at = timezone.now()
        order.request_type = ''
        order.request_status = ''
        order.request_note = ''
        order.requested_at = None
        _restore_stock(order)
        order.save(update_fields=[
            'order_status',
            'cart_status',
            'cancel_reason',
            'cancelled_at',
            'request_type',
            'request_status',
            'request_note',
            'requested_at',
            'updated_at',
        ])

        refund_notice, _ = _cancel_refund_notice(order)
        messages.success(
            request,
            'Your order has been cancelled successfully. %s' % refund_notice,
        )

        next_url = request.POST.get('next', '').strip()
        if next_url.startswith('/'):
            return redirect(next_url)
        return redirect('order_detail', order_id=order.order_id)

    allowed = {
        'exchange': order.can_exchange,
        'return': order.can_return,
    }

    if action not in allowed:
        messages.error(request, 'Please choose a valid request.')
        return redirect('order_detail', order_id=order.order_id)

    if not allowed[action]:
        messages.error(
            request,
            'A %s request is not available for this order right now.' % action,
        )
        return redirect('order_detail', order_id=order.order_id)

    order.requested_at = timezone.now()
    order.request_note = note
    order.request_type = 'Exchange' if action == 'exchange' else 'Return'
    order.request_status = 'Requested'

    order.save(update_fields=[
        'request_type',
        'request_status',
        'request_note',
        'requested_at',
        'updated_at',
    ])

    messages.success(
        request,
        'Your %s request for order #%s has been submitted.'
        % (action.lower(), order.order_id),
    )

    next_url = request.POST.get('next', '').strip()
    if next_url.startswith('/'):
        return redirect(next_url)
    return redirect('order_detail', order_id=order.order_id)


def order_request_decision(request, order_id):
    """Let vendors approve or reject a customer request for their own products."""
    if request.method != 'POST':
        return redirect('home')

    user = _session_user(request)
    if user is None or user.role != 'vendor':
        if user is not None and user.role == 'administrator':
            messages.error(
                request,
                'Administrators can monitor requests but cannot approve or reject them.',
            )
            return redirect('admin_orders')
        messages.error(request, 'You do not have permission to review requests.')
        return redirect('home')

    order = get_object_or_404(
        Order.objects.select_related('product_id'),
        order_id=order_id,
    )

    if order.product_id.user_id != user.id:
        messages.error(request, 'You can only review requests for your own products.')
        return redirect('vendor_dashboard')

    if not order.has_open_request:
        messages.error(request, 'This order has no open request.')
        return redirect('order_detail', order_id=order.order_id)

    decision = request.POST.get('decision', '').strip().lower()
    if decision not in ('approve', 'reject'):
        messages.error(request, 'Please choose approve or reject.')
        return redirect('order_detail', order_id=order.order_id)

    if decision == 'approve':
        order.request_status = 'Approved'
        if order.request_type == 'Cancel' and order.order_status != 'Cancelled':
            order.order_status = 'Cancelled'
            order.cart_status = 'Cancelled'
            _restore_stock(order)
        message = 'The %s request for order #%s was approved.' % (
            order.request_type.lower(), order.order_id,
        )
    else:
        order.request_status = 'Rejected'
        message = 'The %s request for order #%s was rejected.' % (
            order.request_type.lower(), order.order_id,
        )

    order.save(update_fields=['request_status', 'order_status', 'cart_status', 'updated_at'])
    messages.success(request, message)

    next_url = request.POST.get('next', '').strip()
    if next_url.startswith('/'):
        return redirect(next_url)
    return redirect('vendor_dashboard')


def order_status_update(request, order_id):
    """Let vendors move an order along its tracking status and tracking details."""
    if request.method != 'POST':
        return redirect('home')

    user = _session_user(request)
    if user is None or user.role != 'vendor':
        if user is not None and user.role == 'administrator':
            messages.error(
                request,
                'Administrators can monitor orders but cannot change their status or tracking details.',
            )
            return redirect('admin_orders')
        messages.error(request, 'You do not have permission to update orders.')
        return redirect('home')

    order = get_object_or_404(
        Order.objects.select_related('product_id'),
        order_id=order_id,
    )

    if order.product_id.user_id != user.id:
        messages.error(request, 'You can only update orders for your own products.')
        return redirect('vendor_dashboard')

    update_target = request.POST.get('update_target', '').strip().lower()
    has_status = 'order_status' in request.POST
    has_tracking = 'tracking_number' in request.POST
    update_status = update_target == 'status' or (not update_target and has_status)
    update_tracking = update_target == 'tracking' or (not update_target and has_tracking)

    update_fields = []
    success_parts = []

    if update_status:
        new_status = request.POST.get('order_status', '').strip()
        valid_statuses = dict(Order.ORDER_STATUS_CHOICES)
        if new_status not in valid_statuses:
            messages.error(request, 'Please choose a valid order status.')
            next_url = request.POST.get('next', '').strip()
            if next_url.startswith('/'):
                return redirect(next_url)
            return redirect('vendor_dashboard')
        order.order_status = new_status
        update_fields.append('order_status')
        success_parts.append('status updated to %s' % new_status)

    if update_tracking:
        order.tracking_number = request.POST.get('tracking_number', '').strip()
        update_fields.append('tracking_number')
        if order.tracking_number:
            success_parts.append('tracking number saved')
        else:
            success_parts.append('tracking number cleared')

    if not update_fields:
        messages.error(request, 'No changes were submitted for this order.')
    else:
        update_fields.append('updated_at')
        # Save unique fields in a stable order.
        seen = set()
        ordered_fields = []
        for field in update_fields:
            if field not in seen:
                seen.add(field)
                ordered_fields.append(field)
        order.save(update_fields=ordered_fields)
        messages.success(
            request,
            'Order #%s: %s.' % (order.order_id, ', '.join(success_parts)),
        )

    next_url = request.POST.get('next', '').strip()
    if next_url.startswith('/'):
        return redirect(next_url)
    return redirect('vendor_dashboard')
