from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.reverse import reverse
from rest_framework.routers import DefaultRouter

from orders.api import OrderViewSet
from payments.api import PaymentViewSet
from products.api import ProductViewSet
from users.api import (
    LoginAPIView,
    LogoutAPIView,
    MeAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    RegisterAPIView,
    UserViewSet,
)

@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request, format=None):
    return Response({
        'register': reverse('api_register', request=request, format=format),
        'login': reverse('api_login', request=request, format=format),
        'logout': reverse('api_logout', request=request, format=format),
        'me': reverse('api_me', request=request, format=format),
        'password_reset': reverse(
            'api_password_reset', request=request, format=format
        ),
        'users': reverse('user-list', request=request, format=format),
        'products': reverse('product-list', request=request, format=format),
        'orders': reverse('order-list', request=request, format=format),
        'payments': reverse('payment-list', request=request, format=format),
    })


router = DefaultRouter()
router.register('users', UserViewSet, basename='user')
router.register('products', ProductViewSet, basename='product')
router.register('orders', OrderViewSet, basename='order')
router.register('payments', PaymentViewSet, basename='payment')

urlpatterns = [
    path('auth/register/', RegisterAPIView.as_view(), name='api_register'),
    path('auth/login/', LoginAPIView.as_view(), name='api_login'),
    path('auth/logout/', LogoutAPIView.as_view(), name='api_logout'),
    path('auth/me/', MeAPIView.as_view(), name='api_me'),
    path(
        'auth/password-reset/',
        PasswordResetRequestAPIView.as_view(),
        name='api_password_reset',
    ),
    path(
        'auth/password-reset/confirm/',
        PasswordResetConfirmAPIView.as_view(),
        name='api_password_reset_confirm',
    ),
    path('', api_root, name='api_root'),
    path('', include(router.urls)),
]
