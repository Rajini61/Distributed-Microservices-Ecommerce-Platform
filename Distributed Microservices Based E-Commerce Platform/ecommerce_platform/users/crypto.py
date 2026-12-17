"""
Field-level encryption helpers for sensitive user data (e.g. bank account
numbers).

The encryption key is read from settings.BANK_ENCRYPTION_KEY. In development
only, it falls back to a key derived from SECRET_KEY. Set a stable key before
rotating SECRET_KEY or existing ciphertext becomes unreadable.

Encrypted values are stored with an ``enc:`` prefix so plaintext legacy
values remain readable until they are re-saved.
"""

import base64
import hashlib

from django.conf import settings
from cryptography.fernet import Fernet, InvalidToken


PREFIX = 'enc:'


def _fernet():
    key = getattr(settings, 'BANK_ENCRYPTION_KEY', None)
    if key:
        key_bytes = key.encode('utf-8') if isinstance(key, str) else key
        return Fernet(key_bytes)
    derived = hashlib.sha256(
        settings.SECRET_KEY.encode('utf-8') + b':shopzen-bank'
    ).digest()
    return Fernet(base64.urlsafe_b64encode(derived))


def is_encrypted(value):
    return bool(value) and value.startswith(PREFIX)


def encrypt_text(value):
    if not value:
        return value
    token = _fernet().encrypt(value.encode('utf-8')).decode('utf-8')
    return PREFIX + token


def decrypt_text(value):
    if not value:
        return ''
    if not is_encrypted(value):
        return value
    try:
        return _fernet().decrypt(value[len(PREFIX):].encode('utf-8')).decode('utf-8')
    except (InvalidToken, ValueError):
        return value if not value.startswith(PREFIX) else ''


def mask_bank_account(value):
    plain = decrypt_text(value)
    if not plain:
        return ''
    return '*' * max(0, len(plain) - 4) + plain[-4:]
