"""Razorpay payment gateway integration.

The gateway is called over HTTPS with the credentials from the environment
(``RAZORPAY_KEY_ID`` / ``RAZORPAY_KEY_SECRET``). Payment success is only ever
accepted after the signature returned by the browser has been verified here,
and optionally after the gateway itself confirmed the payment.

Card numbers, CVV codes and UPI PINs are never sent to, or stored by, this
module. They are validated in the request and then discarded.
"""

import base64
import hashlib
import hmac
import json
from decimal import Decimal
from urllib import error as urlerror
from urllib import request as urlrequest

from django.conf import settings

RAZORPAY_API = 'https://api.razorpay.com/v1'


class GatewayError(Exception):
    """Raised when the gateway cannot be reached or refuses a request."""


def is_configured():
    """True when Razorpay credentials are available."""
    return bool(
        getattr(settings, 'RAZORPAY_KEY_ID', '')
        and getattr(settings, 'RAZORPAY_KEY_SECRET', '')
    )


def public_key_id():
    return getattr(settings, 'RAZORPAY_KEY_ID', '') or ''


def _auth_header():
    raw = '%s:%s' % (settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
    return 'Basic ' + base64.b64encode(raw.encode('utf-8')).decode('utf-8')


def _request(path, payload=None, method='GET'):
    url = RAZORPAY_API + path
    data = None
    request = urlrequest.Request(url, method=method)
    if payload is not None:
        data = json.dumps(payload).encode('utf-8')
        request.data = data
    request.add_header('Authorization', _auth_header())
    request.add_header('Content-Type', 'application/json')
    request.add_header('Accept', 'application/json')

    try:
        with urlrequest.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode('utf-8'))
    except urlerror.HTTPError as error:
        raise GatewayError(
            'The payment gateway returned an error (HTTP %s).' % error.code
        )
    except GatewayError:
        raise
    except Exception as error:  # network / DNS / JSON problems
        raise GatewayError(
            'Could not reach the payment gateway (%s).' % error
        )


def create_order(amount, receipt, notes=None):
    """Create a payment order on Razorpay.

    ``amount`` is a Decimal in rupees; Razorpay expects paise.
    Returns a dict with the gateway order id and the amount it expects.
    """
    if not is_configured():
        raise GatewayError('The payment gateway is not configured.')

    amount_in_paise = int(
        (Decimal(str(amount)) * 100).quantize(Decimal('1'))
    )

    payload = {
        'amount': amount_in_paise,
        'currency': 'INR',
        'receipt': str(receipt)[:40],
        'payment_capture': 1,
    }
    if notes:
        payload['notes'] = {
            key: str(value)[:60] for key, value in notes.items()
        }

    body = _request('/orders', payload=payload, method='POST')
    order_id = body.get('id')
    if not order_id:
        raise GatewayError('The payment gateway did not return an order id.')

    return {
        'id': order_id,
        'amount': body.get('amount', amount_in_paise),
        'currency': body.get('currency', 'INR'),
        'status': body.get('status', 'created'),
    }


def verify_signature(razorpay_order_id, razorpay_payment_id, signature):
    """Verify the signature Razorpay returns after a successful payment.

    The official check is an HMAC-SHA256 of ``order_id|payment_id`` using the
    key secret, compared against the signature sent by the browser.
    """
    if not (razorpay_order_id and razorpay_payment_id and signature):
        return False
    if not is_configured():
        return False

    message = '%s|%s' % (razorpay_order_id, razorpay_payment_id)
    expected = hmac.new(
        settings.RAZORPAY_KEY_SECRET.encode('utf-8'),
        message.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, str(signature))


def fetch_payment(razorpay_payment_id):
    """Fetch the payment object from Razorpay (best effort).

    Returns a dict with at least ``status`` when the gateway could be
    reached, or ``None`` when it could not.
    """
    if not (razorpay_payment_id and is_configured()):
        return None
    try:
        body = _request('/payments/%s' % razorpay_payment_id)
    except GatewayError:
        return None
    return {
        'id': body.get('id'),
        'status': body.get('status'),
        'method': body.get('method'),
        'amount': body.get('amount'),
    }
