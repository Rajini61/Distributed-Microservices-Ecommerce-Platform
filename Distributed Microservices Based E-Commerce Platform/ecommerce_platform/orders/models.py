from django.db import models


class Order(models.Model):

    # Statuses an order can move through. Vendors manage these statuses;
    # Cancelled ends the timeline shown to customers.
    ORDER_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Confirmed', 'Confirmed'),
        ('Processing', 'Processing'),
        ('Shipped', 'Shipped'),
        ('Out for Delivery', 'Out for Delivery'),
        ('Delivered', 'Delivered'),
        ('Cancelled', 'Cancelled'),
    ]

    # Default customer tracking timeline. "Confirmed" is included dynamically
    # when that status is used so existing orders keep their original timeline.
    ORDER_TRACKING_STEPS = [
        'Pending',
        'Processing',
        'Shipped',
        'Out for Delivery',
        'Delivered',
    ]

    ORDER_TRACKING_STEPS_WITH_CONFIRMED = [
        'Pending',
        'Confirmed',
        'Processing',
        'Shipped',
        'Out for Delivery',
        'Delivered',
    ]

    # An order can still be cancelled while it has not been shipped.
    CANCELLABLE_STATUSES = ['Pending', 'Confirmed', 'Processing']

    # Exchange and return are only possible once the order is on its way.
    POST_DELIVERY_STATUSES = ['Shipped', 'Out for Delivery', 'Delivered']

    # Reasons a customer can pick when cancelling an order. The last entry
    # makes the customer type their own reason.
    CANCEL_REASONS = [
        ('Ordered by mistake.', 'Ordered by mistake.'),
        ('Found a better price elsewhere.', 'Found a better price elsewhere.'),
        ('Delivery is taking too long.', 'Delivery is taking too long.'),
        ('Product is no longer required.', 'Product is no longer required.'),
        (
            'Selected the wrong product, size or colour.',
            'Selected the wrong product, size or colour.',
        ),
        ('Payment-related issue.', 'Payment-related issue.'),
        ('Changed my mind.', 'Changed my mind.'),
        ('Other reason', 'Other reason'),
    ]

    OTHER_REASON = 'Other reason'

    order_id = models.AutoField(primary_key=True)

    product_id = models.ForeignKey(
        'products.Product',
        on_delete=models.PROTECT,
        db_column='product_id'
    )

    user_id = models.ForeignKey(
        'users.User',
        on_delete=models.PROTECT,
        db_column='user_id'
    )

    order_status = models.CharField(
        max_length=30,
        choices=ORDER_STATUS_CHOICES,
        default='Pending'
    )

    # Courier / tracking reference shared with the customer.
    tracking_number = models.CharField(max_length=100, blank=True)

    # Why the customer cancelled the order and when it happened.
    cancel_reason = models.CharField(max_length=255, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    # Cancel / exchange / return request raised by the customer.
    REQUEST_TYPE_CHOICES = [
        ('Cancel', 'Cancel'),
        ('Exchange', 'Exchange'),
        ('Return', 'Return'),
    ]

    REQUEST_STATUS_CHOICES = [
        ('Requested', 'Requested'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    request_type = models.CharField(
        max_length=20,
        choices=REQUEST_TYPE_CHOICES,
        blank=True,
    )
    request_status = models.CharField(
        max_length=20,
        choices=REQUEST_STATUS_CHOICES,
        blank=True,
    )
    request_note = models.TextField(blank=True)
    requested_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    quantity = models.PositiveIntegerField(default=1)

    product_name = models.CharField(max_length=200)
    product_review = models.TextField(blank=True)

    product_image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True
    )

    cart_id = models.IntegerField(null=True, blank=True)
    cart_status = models.CharField(max_length=30, blank=True)

    about = models.TextField(blank=True)

    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True
    )

    help = models.TextField(blank=True)
    contact_us = models.TextField(blank=True)

    def __str__(self):
        return f"Order {self.order_id}"

    @property
    def tracking_steps(self):
        """Tracking timeline for this order.

        Each step is a dict with a label and a state of 'done', 'current' or
        'todo'. Cancelled orders do not have a delivery timeline.

        "Confirmed" is shown only for orders using that status so previously
        placed orders keep their original timeline.
        """
        if self.order_status == 'Cancelled':
            return []

        if self.order_status == 'Confirmed':
            steps = Order.ORDER_TRACKING_STEPS_WITH_CONFIRMED
        else:
            steps = Order.ORDER_TRACKING_STEPS

        try:
            current = steps.index(self.order_status)
        except ValueError:
            current = 0

        return [
            {
                'label': label,
                'state': 'done' if index < current else (
                    'current' if index == current else 'todo'
                ),
            }
            for index, label in enumerate(steps)
        ]

    @property
    def has_open_request(self):
        """True while a cancel / exchange / return request is awaiting review."""
        return bool(self.request_type) and self.request_status == 'Requested'

    @property
    def can_cancel(self):
        """Cancellation is only possible before the order is shipped."""
        return (
            self.order_status in Order.CANCELLABLE_STATUSES
            and not self.has_open_request
        )

    @property
    def can_exchange(self):
        """An exchange can be requested once the order is on its way."""
        return (
            self.order_status in Order.POST_DELIVERY_STATUSES
            and not self.has_open_request
        )

    @property
    def can_return(self):
        """A return can be requested once the order is on its way."""
        return (
            self.order_status in Order.POST_DELIVERY_STATUSES
            and not self.has_open_request
        )