from django.urls import path

from payments.views import (
    payment_methods,
    payment_history,
    payment_detail,
    admin_payment_list,
    admin_payment_detail,
)

app_name = 'payments'

urlpatterns = [
    # Customer payment methods
    path('methods/', payment_methods, name='payment_methods'),
    path('history/', payment_history, name='payment_history'),
    path('list/', payment_history, name='payment_list'),
    path('detail/<int:payment_id>/', payment_detail, name='payment_detail'),

    # Admin payment management
    path('admin/list/', admin_payment_list, name='admin_payment_list'),
    path('admin/detail/<int:payment_id>/', admin_payment_detail, name='admin_payment_detail'),
]