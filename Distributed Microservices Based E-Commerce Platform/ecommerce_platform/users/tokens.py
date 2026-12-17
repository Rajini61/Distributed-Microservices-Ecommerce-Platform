from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from users.models import User


class UserPasswordResetTokenGenerator(PasswordResetTokenGenerator):
    """Password reset tokens for the project's custom User model."""

    def _make_hash_value(self, user, timestamp):
        # The token stops working as soon as the password or the user is
        # updated, or when PASSWORD_RESET_TIMEOUT expires.
        return (
            f'{user.pk}{user.password}{timestamp}{user.email}{user.updated_at}'
        )


password_reset_token = UserPasswordResetTokenGenerator()


def build_password_reset_uid(user):
    return urlsafe_base64_encode(force_bytes(user.pk))


def get_user_from_uidb64(uidb64):
    try:
        user_id = force_str(urlsafe_base64_decode(uidb64))
        return User.objects.get(pk=user_id)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None
