from django.db import models

# Create your models here.


class Payment(models.Model):

    PAYMENT_TYPE_CHOICES = [
        ('UPI', 'UPI'),
        ('Card', 'Credit Card'),
        ('Debit Card', 'Debit Card'),
        ('Net Banking', 'Net Banking'),
        ('Wallet', 'Wallet'),
        ('COD', 'Cash on Delivery'),
    ]

    PAYMENT_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Success', 'Success'),
        ('Failed', 'Failed'),
        ('Refunded', 'Refunded'),
    ]

    user = models.ForeignKey(
        'users.User',
        on_delete=models.PROTECT,
        related_name='payments'
    )
    
    order = models.ForeignKey(
        'orders.Order',
        on_delete=models.PROTECT,
        related_name='payments'
    )

    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPE_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default='Pending'
    )

    # Transaction reference / UTR number for the payment.
    utr_no = models.CharField(max_length=100, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)

    # Which gateway handled the payment ('razorpay' for online payments).
    gateway = models.CharField(max_length=20, blank=True)

    # Order created on the gateway, used to verify the payment afterwards.
    gateway_order_id = models.CharField(max_length=100, blank=True)

    # The choice the customer made inside a method (UPI app, bank, wallet).
    # No card numbers, CVV or UPI PINs are ever stored.
    method_detail = models.CharField(max_length=100, blank=True)

    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Payment {self.id} - {self.status}"