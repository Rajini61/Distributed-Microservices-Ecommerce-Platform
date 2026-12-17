from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed

from users.models import AuthToken


class AuthTokenAuthentication(BaseAuthentication):
    """Token authentication using the project's custom User model.

    Clients send: Authorization: Token <key>
    """

    keyword = 'Token'

    def authenticate(self, request):
        auth = get_authorization_header(request).split()

        if not auth or auth[0].lower() != self.keyword.lower().encode():
            return None

        if len(auth) != 2:
            raise AuthenticationFailed(
                'Invalid token header. Use "Authorization: Token <key>".'
            )

        try:
            key = auth[1].decode()
        except UnicodeError:
            raise AuthenticationFailed(
                'Invalid token header. Token contains invalid characters.'
            )

        try:
            token = AuthToken.objects.select_related('user').get(key=key)
        except AuthToken.DoesNotExist:
            raise AuthenticationFailed('Invalid token.')

        if not token.user.is_active:
            raise AuthenticationFailed('User inactive or deleted.')

        return token.user, token

    def authenticate_header(self, request):
        return self.keyword
