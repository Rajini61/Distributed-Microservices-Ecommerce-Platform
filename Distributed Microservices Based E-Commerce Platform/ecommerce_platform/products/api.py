from django.db.models import Q
from rest_framework import viewsets

from products.models import Product
from products.serializers import ProductSerializer
from users.permissions import IsVendorOrAdministratorOrReadOnly


class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsVendorOrAdministratorOrReadOnly]

    def get_queryset(self):
        queryset = Product.objects.select_related('user').order_by('-created_at')
        user = self.request.user

        if not (user and user.is_authenticated):
            return queryset.filter(is_active=True)

        if user.role == 'administrator':
            return queryset

        if user.role == 'vendor':
            return queryset.filter(Q(is_active=True) | Q(user=user))

        return queryset.filter(is_active=True)

    def _save_owner(self, serializer, allow_reassign=False):
        user = self.request.user
        if (
            allow_reassign
            and user.role == 'administrator'
            and 'user' in serializer.validated_data
        ):
            serializer.save()
        elif allow_reassign:
            serializer.save(user=serializer.instance.user)
        else:
            serializer.save(user=user)

    def perform_create(self, serializer):
        self._save_owner(serializer)

    def perform_update(self, serializer):
        self._save_owner(serializer, allow_reassign=True)
