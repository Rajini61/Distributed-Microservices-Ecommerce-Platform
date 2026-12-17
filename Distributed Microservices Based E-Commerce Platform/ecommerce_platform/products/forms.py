from django import forms

from products.models import Product

PRODUCT_TYPE_CHOICES = [
    ('', 'Select Product Type'),
    ('Shirts', 'Shirts'),
    ('T-Shirts', 'T-Shirts'),
    ('Jeans', 'Jeans'),
    ('Trousers', 'Trousers'),
    ('Dresses', 'Dresses'),
    ('Kurtis', 'Kurtis'),
    ('Sarees', 'Sarees'),
    ('Tops', 'Tops'),
    ('Jackets', 'Jackets'),
    ('Hoodies', 'Hoodies'),
    ('Sweatshirts', 'Sweatshirts'),
    ('Leggings', 'Leggings'),
    ('Skirts', 'Skirts'),
    ('Boys Clothing', 'Boys Clothing'),
    ('Girls Clothing', 'Girls Clothing'),
    ('Kids T-Shirts', 'Kids T-Shirts'),
    ('Kids Shirts', 'Kids Shirts'),
    ('Kids Dresses', 'Kids Dresses'),
    ('Kids Jeans', 'Kids Jeans'),
    ('Kids Ethnic Wear', 'Kids Ethnic Wear'),
    ('Western Wear', 'Western Wear'),
    ('Ethnic Wear', 'Ethnic Wear'),
    ('Casual Wear', 'Casual Wear'),
    ('Formal Wear', 'Formal Wear'),
    ('Traditional Wear', 'Traditional Wear'),
    ('Handbags', 'Handbags'),
    ('Belts', 'Belts'),
    ('Caps', 'Caps'),
    ('Scarves', 'Scarves'),
    ('Accessories', 'Accessories'),
]

CATEGORY_TYPE_CHOICES = [
    ('', 'Select Fashion Category / Style (Optional)'),
    ('Western Wear', 'Western Wear'),
    ('Ethnic Wear', 'Ethnic Wear'),
    ('Casual Wear', 'Casual Wear'),
    ('Formal Wear', 'Formal Wear'),
    ('Traditional Wear', 'Traditional Wear'),
    ('Accessories', 'Accessories'),
]


class ProductForm(forms.ModelForm):
    """Form used by vendors to add a new product to their catalogue."""

    product_type = forms.ChoiceField(
        choices=PRODUCT_TYPE_CHOICES,
        required=True,
    )
    category_type = forms.ChoiceField(
        choices=CATEGORY_TYPE_CHOICES,
        required=False,
    )

    class Meta:
        model = Product
        fields = [
            'product_name',
            'brand',
            'price',
            'size',
            'color',
            'fabric',
            'gender',
            'product_type',
            'weight',
            'category_id',
            'category_type',
            'product_review',
            'product_image',
            'quality',
            'quantity',
            'is_active',
        ]
        widgets = {
            'product_review': forms.Textarea(attrs={'rows': 4}),
        }
