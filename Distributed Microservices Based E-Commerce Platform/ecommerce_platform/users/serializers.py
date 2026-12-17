from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from users.models import User
from users.tokens import get_user_from_uidb64, password_reset_token


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = [
            'id',
            'firstname',
            'lastname',
            'email',
            'password',
            'mobile',
            'address',
            'gender',
            'role',
            'business_name',
            'business_type',
            'business_address',
            'gst_number',
            'vendor_status',
            'bank_name',
            'ifsc_code',
            'is_active',
            'is_verified',
            'date_joined',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'date_joined',
            'created_at',
            'updated_at',
        ]

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if not password:
            raise serializers.ValidationError(
                {'password': 'This field is required.'}
            )
        try:
            validate_password(password)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {'password': error.messages}
            )

        user = User(**validated_data)
        user.password = make_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)

        if password:
            try:
                validate_password(password, user=user)
            except DjangoValidationError as error:
                raise serializers.ValidationError(
                    {'password': error.messages}
                )
            user.password = make_password(password)
            user.save(update_fields=['password', 'updated_at'])
            user.auth_tokens.all().delete()

        return user


class ProfileSerializer(UserSerializer):
    """Fields a signed-in user may change on their own account."""

    class Meta(UserSerializer.Meta):
        read_only_fields = UserSerializer.Meta.read_only_fields + [
            'email',
            'role',
            'is_active',
            'is_verified',
        ]


class RegisterSerializer(serializers.Serializer):
    firstname = serializers.CharField(max_length=100)
    lastname = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    mobile = serializers.CharField(max_length=15)
    gender = serializers.ChoiceField(
        choices=['male', 'female', 'non-binary', 'prefer-not-to-say']
    )
    address = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate_email(self, value):
        email = value.strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError('Email already registered.')
        return email

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                {'confirm_password': 'Passwords do not match.'}
            )
        try:
            validate_password(attrs['password'])
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {'password': error.messages}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        return User.objects.create(
            password=make_password(password),
            role='customer',
            is_active=True,
            is_verified=False,
            address=validated_data.pop('address', ''),
            **validated_data,
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs['email'].strip().lower()
        user = User.objects.filter(email__iexact=email).first()

        if user is None or not check_password(
            attrs['password'], user.password
        ):
            raise serializers.ValidationError(
                {'detail': 'Invalid email or password.'}
            )

        if not user.is_active:
            raise serializers.ValidationError(
                {'detail': 'Your account is inactive.'}
            )

        attrs['user'] = user
        return attrs


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = get_user_from_uidb64(attrs['uid'])

        if (
            user is None
            or not user.is_active
            or not password_reset_token.check_token(user, attrs['token'])
        ):
            raise serializers.ValidationError(
                {'token': 'This reset link is invalid or has expired.'}
            )

        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError(
                {'confirm_password': 'Passwords do not match.'}
            )

        try:
            validate_password(attrs['password'], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {'password': error.messages}
            )

        attrs['user'] = user
        return attrs
