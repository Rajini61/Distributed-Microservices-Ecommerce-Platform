from rest_framework import serializers

from payments.models import Payment
from users.models import User


class PaymentSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
    )

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['id', 'created_at']

    def validate(self, attrs):
        request = self.context.get('request')
        order = attrs.get('order') or getattr(self.instance, 'order', None)

        if (
            request is not None
            and request.user.role != 'administrator'
            and order is not None
            and order.user_id != request.user
        ):
            raise serializers.ValidationError(
                {'order': 'You can only pay for your own orders.'}
            )

        return attrs
