"""Branded ShopZen order emails.

The HTML lives in ``orders/templates/emails/`` so it can be edited without
touching Python. Images (the ShopZen logo and the product photos) are sent as
inline ``cid:`` attachments so they also show up on devices that cannot reach
the development server. When a public site url is configured the absolute
https url is used instead.

No card data, CVV codes or UPI PINs are ever part of these emails.
"""

import mimetypes
import os
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from io import BytesIO

from django.conf import settings
from django.template.loader import render_to_string
from django.templatetags.static import static

LOGO_PATH = 'image/shopzen-logo.jpeg'
LOGO_CID = 'shopzen-logo'


def public_base_url():
    """Absolute https base url of the storefront (empty when not public)."""
    url = (getattr(settings, 'SITE_URL', '') or '').strip().rstrip('/')
    if not url:
        return ''
    if 'localhost' in url or '127.0.0.1' in url:
        return ''
    return url


def logo_path():
    """Absolute path of the ShopZen logo file."""
    try:
        return staticfiles_path(LOGO_PATH)
    except Exception:
        return ''


def staticfiles_path(relative_path):
    """Resolve a static file to an absolute path on disk."""
    try:
        from django.contrib.staticfiles import finders
        found = finders.find(relative_path)
        if found:
            return found
    except Exception:
        pass
    fallback = os.path.join(
        settings.BASE_DIR, 'users', 'static', relative_path.replace('/', os.sep)
    )
    return fallback if os.path.exists(fallback) else ''


def _image_payload(path, max_size=(720, 720)):
    """Return (bytes, content_type) for an image, converted to JPEG."""
    try:
        from PIL import Image
    except ImportError:
        return None, None

    try:
        with Image.open(path) as image:
            if image.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', image.size, (255, 255, 255))
                image = image.convert('RGBA')
                background.paste(image, mask=image.split()[-1])
                image = background
            else:
                image = image.convert('RGB')
            image.thumbnail(max_size)
            buffer = BytesIO()
            image.save(buffer, format='JPEG', quality=88, optimize=True)
            return buffer.getvalue(), 'image/jpeg'
    except Exception:
        return None, None


def attach_inline_image(email, cid, path):
    """Attach an image so it can be referenced as ``cid:<cid>``."""
    if not path or not os.path.exists(path):
        return False
    payload, content_type = _image_payload(path)
    if payload:
        part = MIMEImage(payload, _subtype='jpeg')
    else:
        # No image library available: attach the original file instead.
        with open(path, 'rb') as handle:
            payload = handle.read()
        guessed, _ = mimetypes.guess_type(path)
        content_type = guessed or 'application/octet-stream'
        part = MIMEBase(*content_type.split('/'))
        part.set_payload(payload)
        part.add_header('Content-Transfer-Encoding', 'base64')
    part.add_header('Content-ID', '<%s>' % cid)
    part.add_header('Content-Disposition', 'inline', filename='%s%s' % (
        cid, os.path.splitext(path)[1] or '.jpg'
    ))
    email.attach(part)
    return True


def _money(value):
    currency = getattr(settings, 'CURRENCY_SYMBOL', '$')
    try:
        return '%s%.2f' % (currency, float(value))
    except (TypeError, ValueError):
        return '%s0.00' % currency


def _rows(entries, base_url):
    """Build the product rows for the email templates."""
    rows = []
    attachments = []
    for entry in entries:
        order = entry['order']
        product = order.product_id
        image_url = ''
        image_file = ''

        if getattr(product, 'product_image', None):
            try:
                image_file = product.product_image.path
            except (ValueError, NotImplementedError):
                image_file = ''
            if image_file and os.path.exists(image_file):
                if base_url:
                    image_url = '%s%s' % (base_url, product.product_image.url)
                else:
                    cid = 'product-%s' % product.id
                    image_url = 'cid:%s' % cid
                    attachments.append((cid, image_file))

        qty = entry.get('quantity', order.quantity)
        unit_price = entry.get('price', product.price)
        rows.append({
            'name': product.product_name,
            'brand': product.brand or 'ShopZen',
            'qty': qty,
            'unit_price': unit_price,
            'unit_price_display': _money(unit_price),
            'line_total': unit_price * qty,
            'line_total_display': _money(unit_price * qty),
            'image_url': image_url,
        })
    return rows, attachments


def _logo_context(base_url, attachments):
    """Logo url for the templates plus its inline attachment when needed."""
    if base_url:
        return '%s%s' % (base_url, static(LOGO_PATH)), attachments
    path = logo_path()
    if path and os.path.exists(path):
        attachments.append((LOGO_CID, path))
        return 'cid:%s' % LOGO_CID, attachments
    return '', attachments


def build_order_confirmation_email(user, entries, order_ids, address, phone,
                                    payment_method, payment_status, total,
                                    order_date=''):
    """Build the customer order confirmation email.

    Returns a dict with subject, html, text and the inline attachments.
    """
    base_url = public_base_url()
    attachments = []
    logo_url, attachments = _logo_context(base_url, attachments)
    rows, row_attachments = _rows(entries, base_url)
    attachments += row_attachments

    order_label = ', '.join('#%s' % order_id for order_id in order_ids) or '-'
    order_status = 'Pending'
    if entries:
        order_status = getattr(entries[0]['order'], 'order_status', 'Pending') or 'Pending'

    context = {
        'logo_url': logo_url,
        'order_id': order_label,
        'order_date': order_date,
        'order_status': order_status,
        'payment_method': payment_method,
        'payment_status': payment_status,
        'total_display': _money(total),
        'total': total,
        'item_count': len(rows),
        'total_quantity': sum(int(row['qty'] or 0) for row in rows),
        'rows': rows,
        'first_name': user.firstname,
        'customer_name': ('%s %s' % (user.firstname, user.lastname)).strip(),
        'email': user.email,
        'phone': phone or user.mobile,
        'address': address or user.address,
    }

    return {
        'subject': 'Your ShopZen order %s is confirmed' % order_label,
        'html': render_to_string('emails/order_confirmation.html', context),
        'text': render_to_string('emails/order_confirmation.txt', context),
        'attachments': attachments,
    }


def build_vendor_order_notification(vendor, customer, entries, order_ids,
                                     address, phone, payment_method,
                                     payment_status, total, order_date=''):
    """Build the new order notification for the vendor of those products."""
    base_url = public_base_url()
    attachments = []
    logo_url, attachments = _logo_context(base_url, attachments)
    rows, row_attachments = _rows(entries, base_url)
    attachments += row_attachments

    order_label = ', '.join('#%s' % order_id for order_id in order_ids) or '-'
    order_status = 'Pending'
    if entries:
        order_status = getattr(entries[0]['order'], 'order_status', 'Pending') or 'Pending'

    context = {
        'logo_url': logo_url,
        'order_id': order_label,
        'order_date': order_date,
        'order_status': order_status,
        'payment_method': payment_method,
        'payment_status': payment_status,
        'total_display': _money(total),
        'total': total,
        'item_count': len(rows),
        'total_quantity': sum(int(row['qty'] or 0) for row in rows),
        'rows': rows,
        'first_name': vendor.firstname,
        'customer_name': ('%s %s' % (customer.firstname, customer.lastname)).strip(),
        'customer_email': customer.email,
        'customer_phone': phone or customer.mobile,
        'address': address or customer.address,
    }

    return {
        'subject': 'New ShopZen order %s for your products' % order_label,
        'html': render_to_string('emails/vendor_order_notification.html', context),
        'text': render_to_string('emails/vendor_order_notification.txt', context),
        'attachments': attachments,
    }
