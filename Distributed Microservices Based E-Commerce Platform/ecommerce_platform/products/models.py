from django.db import models

# Create your models here.

class Product(models.Model):

    GENDER_CHOICES = [
        ('Men', 'Men'),
        ('Women', 'Women'),
        ('Kids', 'Kids'),
        ('Unisex', 'Unisex'),
    ]

    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='products'
    )

    product_name = models.CharField(max_length=200)
    brand = models.CharField(max_length=100, blank=True)

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    size = models.CharField(max_length=50, blank=True)
    color = models.CharField(max_length=50, blank=True)
    fabric = models.CharField(max_length=100, blank=True)

    gender = models.CharField(
        max_length=10,
        choices=GENDER_CHOICES,
        default='Unisex'
    )

    product_type = models.CharField(max_length=100)
    weight = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True
    )

    category_id = models.PositiveIntegerField(null=True, blank=True)
    category_type = models.CharField(max_length=100, blank=True)

    product_review = models.TextField(blank=True)

    product_image = models.ImageField(
        upload_to='products/',
        blank=True,
        null=True
    )

    quality = models.CharField(max_length=100, blank=True)
    quantity = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.product_name

class Wishlist(models.Model):
    user = models.ForeignKey(
        'users.User',
        on_delete=models.CASCADE,
        related_name='wishlist'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlist_items'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['user', 'product']

    def __str__(self):
        return f'Wishlist: {self.user.email} - {self.product.product_name}'
