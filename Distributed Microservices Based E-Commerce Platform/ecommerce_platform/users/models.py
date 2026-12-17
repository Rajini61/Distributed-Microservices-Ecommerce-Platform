import secrets

from django.db import models

from users.crypto import encrypt_text, is_encrypted, mask_bank_account

# Create your models here.

class User(models.Model):

    ROLE_CHOICES = [
        ('customer', 'Customer'),
        ('vendor', 'Vendor'),
        ('administrator', 'Administrator'),
    ]

    VENDOR_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    # Personal details
    firstname = models.CharField(max_length=100)
    lastname = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    mobile = models.CharField(max_length=15)
    address = models.TextField()
    gender = models.CharField(max_length=20, blank=True)
    # User role
    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='guest'
    )

    # Vendor details
    business_name = models.CharField(max_length=200, blank=True)
    business_type = models.CharField(max_length=100, blank=True)
    business_address = models.TextField(blank=True)
    gst_number = models.CharField(
        max_length=15,
        unique=True,
        null=True,
        blank=True
    )

    vendor_status = models.CharField(
        max_length=20,
        choices=VENDOR_STATUS_CHOICES,
        default='Pending'
    )

    # Bank details
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=255, blank=True)
    ifsc_code = models.CharField(max_length=11, blank=True)

    # Account status
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)

    # Date and time details
    date_joined = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Authentication-related helpers used by third-party integrations.
    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def save(self, *args, **kwargs):
        # Bank account numbers are stored encrypted at rest. Encryption is
        # idempotent because already-encrypted values carry the "enc:" prefix.
        if self.bank_account_number and not is_encrypted(self.bank_account_number):
            self.bank_account_number = encrypt_text(self.bank_account_number)
        super().save(*args, **kwargs)

    def bank_account_number_masked(self):
        return mask_bank_account(self.bank_account_number)

    def __str__(self):
        return self.email


class AuthToken(models.Model):
    """API token for a user. A user may have one token per device/client."""

    key = models.CharField(max_length=64, primary_key=True)
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='auth_tokens'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.key:
            self.key = secrets.token_hex(32)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'Token for {self.user.email}'