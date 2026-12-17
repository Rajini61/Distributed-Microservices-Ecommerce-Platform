"""URL configuration for ecommerce_platform project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/url
Examples:
Function views
    1. Add an import: from my_app import views
    2. Add a URL to urlpatterns: path('', views.home, name='home')
Class-based views
    1. Add an import: from other_app.views import Home
    2. Add a URL to urlpatterns: path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns: path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.views.generic import RedirectView

from products.views import (
    product_create,
    product_detail,
    product_delete,
    product_edit,
    products,
    product_listing,
    wishlist_add,
    wishlist,
    wishlist_clear,
)
from orders.views import (
    cart_page,
    checkout,
    checkout_complete,
    checkout_payment_failed,
    checkout_payment_verify,
    order_detail,
    order_request_decision,
    order_service_request,
    order_status_update,
    order_tracking,
)
from users.views import (
    about,
    become_vendor,
    contact,
    customer_register,
    home,
    login,
    logout,
    password_reset,
    password_reset_complete,
    password_reset_confirm,
    password_reset_done,
    privacy,
    register,
    terms,
    vendor_register,
)

urlpatterns = [
    path("api/", include("ecommerce_platform.api_urls")),
    path("products/", include("products.urls")),
    path("products/", products, name="products"),
    path("products/add/", product_create, name="product_create"),
    path("products/<int:product_id>/", product_detail, name="product_detail"),
    path("products/<int:product_id>/edit/", product_edit, name="product_edit"),
    path("products/<int:product_id>/delete/", product_delete, name="product_delete"),
    path("product-listing/", product_listing, name="product_listing"),
    # Wishlist URLs
    path("wishlist/add/<int:product_id>/", wishlist_add, name="wishlist_add"),
    path("wishlist/", wishlist, name="wishlist"),
    path("wishlist/clear/", wishlist_clear, name="wishlist_clear"),
    path("checkout/", checkout, name="checkout"),
    path("checkout/complete/", checkout_complete, name="checkout_complete"),
    path(
        "checkout/payment/verify/",
        checkout_payment_verify,
        name="checkout_payment_verify",
    ),
    path(
        "checkout/payment/failed/",
        checkout_payment_failed,
        name="checkout_payment_failed",
    ),
    path("cart/", cart_page, name="cart"),
    # Order tracking for customers and order status controls for staff.
    path("orders/", order_tracking, name="order_tracking"),
    path("orders/<int:order_id>/", order_detail, name="order_detail"),
    path(
        "orders/<int:order_id>/request/",
        order_service_request,
        name="order_service_request",
    ),
    path(
        "orders/<int:order_id>/request/decision/",
        order_request_decision,
        name="order_request_decision",
    ),
    path(
        "orders/<int:order_id>/status/",
        order_status_update,
        name="order_status_update",
    ),
    path("login/", login, name="login"),
    path("logout/", logout, name="logout"),
    path("vendor-register/", vendor_register, name="vendor_register"),
    # Dashboard, profile and admin routes.
    path("", include("users.urls")),
    # Payment methods, history and admin payment views.
    path("payments/", include("payments.urls")),
    # Password reset uses the project's custom views (email-based users).
    path("password-reset/", password_reset, name="password_reset"),
    path("password-reset/done/", password_reset_done, name="password_reset_done"),
    path(
        "password-reset/confirm/<str:uidb64>/<str:token>/",
        password_reset_confirm,
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        password_reset_complete,
        name="password_reset_complete",
    ),
    # Keep old /accounts/login/ links working by sending them to the real login page.
    path(
        "accounts/login/",
        RedirectView.as_view(pattern_name="login", permanent=False),
        name="accounts_login",
    ),
    path("", home, name="home"),
    path("about/", about, name="about"),
    path("contact/", contact, name="contact"),
    path("register/", register, name="register"),
    path("customer-register/", customer_register, name="customer_register"),
    path("become-vendor/", become_vendor, name="become_vendor"),
    path("privacy/", privacy, name="privacy"),
    path("terms/", terms, name="terms"),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )