from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.urls import reverse
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from users.models import AuthToken, User
from users.permissions import IsAdministrator
from users.serializers import (
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileSerializer,
    RegisterSerializer,
    UserSerializer,
)
from users.tokens import build_password_reset_uid, password_reset_token


def _auth_response(user, token, response_status=status.HTTP_200_OK):
    return Response(
        {
            'token': token.key,
            'user': UserSerializer(user).data,
        },
        status=response_status,
    )


class RegisterAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token = AuthToken.objects.create(user=user)
        return _auth_response(user, token, status.HTTP_201_CREATED)


class LoginAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        token = AuthToken.objects.create(user=user)
        return _auth_response(user, token)


class LogoutAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.auth is not None:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class PasswordResetRequestAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email'].strip().lower()
        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
        ).first()

        payload = {
            'detail': (
                'If an account exists for that email, a reset link has been '
                'sent.'
            )
        }

        if user is not None:
            uidb64 = build_password_reset_uid(user)
            token = password_reset_token.make_token(user)
            reset_url = request.build_absolute_uri(
                reverse(
                    'password_reset_confirm',
                    kwargs={'uidb64': uidb64, 'token': token},
                )
            )

            send_mail(
                subject='Reset your ShopZen password',
                message=(
                    f'Hi {user.firstname},\n\n'
                    'We received a request to reset the password for your '
                    'ShopZen account.\n\n'
                    f'Choose a new password here:\n{reset_url}\n\n'
                    'If you did not request this, you can safely ignore this '
                    'email.\n\n'
                    '- ShopZen'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )

            # Makes testing the API easy while developing.
            if settings.DEBUG:
                payload['uid'] = uidb64
                payload['token'] = token

        return Response(payload)


class PasswordResetConfirmAPIView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data['user']
        user.password = make_password(serializer.validated_data['password'])
        user.save(update_fields=['password', 'updated_at'])

        # Any existing API tokens are no longer valid after a reset.
        user.auth_tokens.all().delete()

        return Response(
            {'detail': 'Password reset successful. Sign in with your new password.'}
        )


class UserViewSet(viewsets.ModelViewSet):
    """Administrator-only user management."""

    queryset = User.objects.all().order_by('id')
    serializer_class = UserSerializer
    permission_classes = [IsAdministrator]
    search_fields = ['email', 'firstname', 'lastname', 'mobile']
    ordering_fields = ['id', 'email', 'date_joined']
