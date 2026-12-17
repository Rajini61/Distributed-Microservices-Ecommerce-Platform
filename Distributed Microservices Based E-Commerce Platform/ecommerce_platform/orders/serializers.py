from rest_framework import serializers

from orders.models import Order
from users.models import User


class OrderSerializer(serializers.ModelSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        required=False,
    )

    class Meta:
        model = Order
        fields = '__all__'
        read_only_fields = ['order_id', 'created_at', 'updated_at']
