"""URL patterns for user-related dashboard routes."""

from django.urls import path

from users.views import (
    admin_dashboard,
    admin_customers,
    admin_vendors,
    admin_catalogue,
    admin_category_management,
    admin_orders,
    admin_payments,
    admin_reports,
    admin_settings,
    admin_audit,
    approve_vendor,
    customer_dashboard,
    vendor_dashboard,
    reject_vendor,
    profile,
    help,
)

urlpatterns = [
    # Vendor Dashboard URLs
    path("dashboard/vendor/", vendor_dashboard, name="vendor_dashboard"),
    # Customer Dashboard URL
    path("dashboard/customer/", customer_dashboard, name="customer_dashboard"),
    # Admin Dashboard URLs
    path("dashboard/admin/", admin_dashboard, name="admin_dashboard"),
    path("dashboard/admin/customers/", admin_customers, name="admin_customers"),
    path("dashboard/admin/vendors/", admin_vendors, name="admin_vendors"),
    path("dashboard/admin/catalogue/", admin_catalogue, name="admin_catalogue"),
    path("dashboard/admin/orders/", admin_orders, name="admin_orders"),
    path("dashboard/admin/payments/", admin_payments, name="admin_payments"),
    path("dashboard/admin/audit/", admin_audit, name="admin_audit"),
    path("dashboard/admin/categories/", admin_category_management, name="admin_category_management"),
    path("dashboard/admin/reports/", admin_reports, name="admin_reports"),
    path("dashboard/admin/settings/", admin_settings, name="admin_settings"),
    path("dashboard/admin/vendors/<int:user_id>/approve/", approve_vendor, name="approve_vendor"),
    path("dashboard/admin/vendors/<int:user_id>/reject/", reject_vendor, name="reject_vendor"),
    # Profile and auth
    path("profile/", profile, name="profile"),
    # Help page
    path("help/", help, name="help"),
]