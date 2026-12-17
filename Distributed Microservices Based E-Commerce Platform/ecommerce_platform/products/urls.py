from django.urls import path

from products.views import (
    product_detail,
    product_listing,
    wishlist_add,
    wishlist,
    wishlist_clear,
)

app_name = "products"

urlpatterns = [
    path("detail/<int:product_id>/", product_detail, name="product_detail"),
    path("listing/", product_listing, name="product_listing"),
    path("wishlist/add/<int:product_id>/", wishlist_add, name="wishlist_add"),
    path("wishlist/", wishlist, name="wishlist"),
    path("wishlist/clear/", wishlist_clear, name="wishlist_clear"),
]