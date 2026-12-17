from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from payments.models import Payment
from payments.serializers import PaymentSerializer
from users.permissions import (
    IsAdministrator,
    IsCustomerOrAdministrator,
)


class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer

    def get_queryset(self):
        queryset = Payment.objects.select_related(
            'user',
            'order',
        ).order_by('-created_at')
        user = self.request.user

        if user.role == 'administrator':
            return queryset

        if user.role == 'vendor':
            return queryset.filter(order__product_id__user=user)

        return queryset.filter(user=user)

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
            and 'user' in serializer.validated_data
        ):
            serializer.save()
        else:
            serializer.save(user=user)
