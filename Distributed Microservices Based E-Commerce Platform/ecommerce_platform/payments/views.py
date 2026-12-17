"""Legacy payment pages (payment methods, history and admin views).

The storefront checkout in `orders/views.py` is the main payment flow. These
views are kept working with the project's custom session based login so the
payment history and the admin payment screens stay available.
"""

import re
from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from orders.models import Order
from payments.methods import BANKS, PAYMENT_METHODS, UPI_APPS, WALLETS
from payments.models import Payment
from users.models import User


def _session_user(request):
    """Return the user stored in the custom session-based login."""
    user_id = request.session.get('user_id')
    if not user_id:
        return None
    return User.objects.filter(id=user_id, is_active=True).first()


def _require_user(request, role=None):
    """Return (user, redirect_response)."""
    user = _session_user(request)
    if user is None:
        messages.error(request, 'Please sign in to continue.')
        return None, redirect('login')
    if role and request.session.get('user_role') != role:
        messages.error(request, 'You do not have permission to access that page.')
        return None, redirect('home')
    return user, None


def payment_methods(request):
    """Display available payment methods and process payment."""
    user, denied = _require_user(request)
    if denied:
        return denied

    # Orders that still need a payment record.
    pending_orders = Order.objects.filter(
        user_id=user.id,
        order_status__in=['Pending', 'Processing'],
    ).select_related('product_id')

    if request.method == 'POST':
        payment_type = request.POST.get('payment_type')
        order_id = request.POST.get('order_id')

        if not payment_type or not order_id:
            messages.error(request, 'Invalid payment request.')
            return redirect('payment_methods')

        try:
            order = get_object_or_404(Order, id=order_id, user_id=user.id)

            # Validate that order doesn't already have payment
            if Payment.objects.filter(order_id=order.id).exists():
                messages.error(request, 'This order already has a payment recorded.')
                return redirect('payment_methods')

            amount = order.product_id.price

            if payment_type == 'cod':
                with transaction.atomic():
                    order.order_status = 'Processing'
                    order.save(update_fields=['order_status'])

                    Payment.objects.create(
                        user=user,
                        order=order,
                        payment_type='COD',
                        amount=Decimal(str(amount)),
                        status='Pending',
                        utr_no='COD-' + str(order.id),
                    )
                messages.success(
                    request,
                    'Order placed successfully via COD. Order ID: %s' % order.order_id,
                )
                return redirect('checkout_complete')

            if payment_type == 'upi':
                upi_id = request.POST.get('upi_id', '').strip()
                if not upi_id or not re.match(r'^[a-zA-Z0-9._-]+@[a-zA-Z]{2,}$', upi_id):
                    messages.error(request, 'Please enter a valid UPI ID.')
                    return redirect('payment_methods')

                with transaction.atomic():
                    Payment.objects.create(
                        user=user,
                        order=order,
                        payment_type='UPI',
                        amount=Decimal(str(amount)),
                        status='Pending',
                        method_detail=request.POST.get('upi_app', '')[:100],
                        utr_no=upi_id[:100],
                    )
                messages.success(request, 'UPI payment initiated.')
                return redirect('checkout_complete')

            if payment_type in ['credit_card', 'debit_card']:
                card_number = re.sub(r'[\s-]', '', request.POST.get('card_number', ''))
                cardholder = request.POST.get('cardholder_name', '').strip()
                expiry = request.POST.get('card_expiry', '').strip()
                cvv = request.POST.get('card_cvv', '').strip()

                # Security: never store the card number or the CVV.
                if not cardholder or not card_number or not expiry or not cvv:
                    messages.error(request, 'Please fill in all card details.')
                    return redirect('payment_methods')

                with transaction.atomic():
                    Payment.objects.create(
                        user=user,
                        order=order,
                        payment_type=(
                            'Card' if payment_type == 'credit_card' else 'Debit Card'
                        ),
                        amount=Decimal(str(amount)),
                        status='Pending',
                        method_detail=cardholder[:100],
                    )
                messages.success(request, 'Card payment recorded securely.')
                return redirect('checkout_complete')

            if payment_type == 'netbanking':
                bank_name = request.POST.get('bank_name', '').strip()
                if bank_name not in BANKS:
                    messages.error(request, 'Please select a valid bank.')
                    return redirect('payment_methods')

                with transaction.atomic():
                    Payment.objects.create(
                        user=user,
                        order=order,
                        payment_type='Net Banking',
                        amount=Decimal(str(amount)),
                        status='Pending',
                        method_detail=bank_name,
                        bank_name=bank_name,
                    )
                messages.success(request, 'Net banking payment initiated.')
                return redirect('checkout_complete')

            if payment_type == 'wallet':
                wallet_name = request.POST.get('wallet_name', '').strip()
                if wallet_name not in WALLETS:
                    messages.error(request, 'Please select a valid wallet.')
                    return redirect('payment_methods')

                with transaction.atomic():
                    Payment.objects.create(
                        user=user,
                        order=order,
                        payment_type='Wallet',
                        amount=Decimal(str(amount)),
                        status='Pending',
                        method_detail=wallet_name,
                    )
                messages.success(request, 'Wallet payment initiated.')
                return redirect('checkout_complete')

            messages.error(request, 'Selected payment method is not available.')
            return redirect('payment_methods')

        except Exception as error:
            messages.error(request, 'Payment processing error: %s' % error)
            return redirect('payment_methods')

    context = {
        'user': user,
        'pending_orders': pending_orders,
        'payment_type_choices': Payment._meta.get_field('payment_type').choices,
        'status_choices': Payment._meta.get_field('status').choices,
        'payment_methods': PAYMENT_METHODS,
        'upi_apps': UPI_APPS,
        'banks': BANKS,
        'wallets': WALLETS,
    }
    return render(request, 'payments_form.html', context)


def payment_history(request):
    """Display user's payment history."""
    user, denied = _require_user(request)
    if denied:
        return denied

    payments = Payment.objects.filter(user=user).select_related('order').order_by('-created_at')

    context = {
        'user': user,
        'payments': payments,
    }
    return render(request, 'payments_list.html', context)


def payment_detail(request, payment_id):
    """Display detailed payment information."""
    user, denied = _require_user(request)
    if denied:
        return denied

    payment = get_object_or_404(Payment, id=payment_id)

    # Security: Only allow the owner or an administrator to view
    if request.session.get('user_role') not in ['administrator', 'vendor'] and payment.user_id != user.id:
        messages.error(request, 'You do not have permission to view this payment.')
        return redirect('payment_history')

    context = {
        'user': user,
        'payment': payment,
    }
    return render(request, 'payment_detail.html', context)


def admin_payment_list(request):
    """Admin view: List all payments with filtering."""
    user, denied = _require_user(request, role='administrator')
    if denied:
        return denied

    payments = Payment.objects.select_related('order', 'user').order_by('-created_at')

    payment_type = request.GET.get('payment_type')
    payment_status = request.GET.get('status')

    if payment_type:
        payments = payments.filter(payment_type=payment_type)

    if payment_status:
        payments = payments.filter(status=payment_status)

    context = {
        'user': user,
        'payments': payments,
        'payment_type_choices': Payment._meta.get_field('payment_type').choices,
        'status_choices': Payment._meta.get_field('status').choices,
        'selected_type': payment_type,
        'selected_status': payment_status,
    }
    return render(request, 'admin_payment_list.html', context)


def admin_payment_detail(request, payment_id):
    """Admin detailed payment view."""
    user, denied = _require_user(request, role='administrator')
    if denied:
        return denied

    payment = get_object_or_404(Payment, id=payment_id)
    context = {
        'user': user,
        'payment': payment,
    }
    return render(request, 'admin_payment_detail.html', context)
