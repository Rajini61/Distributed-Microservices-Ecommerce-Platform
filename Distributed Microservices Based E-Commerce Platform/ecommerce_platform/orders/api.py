from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from orders.models import Order
from orders.serializers import OrderSerializer
from users.permissions import (
    IsAdministrator,
    IsCustomerOrAdministrator,
)


class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer

    def get_queryset(self):
        queryset = Order.objects.select_related(
            'product_id',
            'user_id',
        ).order_by('-created_at')
        user = self.request.user

        if user.role == 'administrator':
            return queryset

        if user.role == 'vendor':
            return queryset.filter(product_id__user=user)

        return queryset.filter(user_id=user)

    def get_permissions(self):
        if self.action == 'create':
            return [IsCustomerOrAdministrator()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAdministrator()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        user = self.request.user
        if (
            user.role == 'administrator'
            and 'user_id' in serializer.validated_data
        ):
            serializer.save()
        else:
            serializer.save(user_id=user)
