from rest_framework.permissions import SAFE_METHODS, BasePermission


def _is_authenticated(user):
    return bool(user and user.is_authenticated)


class IsAdministrator(BasePermission):
    def has_permission(self, request, view):
        return (
            _is_authenticated(request.user)
            and request.user.role == 'administrator'
        )


class IsVendorOrAdministrator(BasePermission):
    def has_permission(self, request, view):
        return (
            _is_authenticated(request.user)
            and request.user.role in ('vendor', 'administrator')
        )


class IsCustomerOrAdministrator(BasePermission):
    def has_permission(self, request, view):
        return (
            _is_authenticated(request.user)
            and request.user.role in ('customer', 'administrator')
        )


class IsOwnerOrAdministrator(BasePermission):
    """Object-level check for models with a ``user`` or ``user_id`` owner."""

    owner_field = 'user'

    def has_object_permission(self, request, view, obj):
        if request.user.role == 'administrator':
            return True
        owner = getattr(obj, self.owner_field, None)
        return owner == request.user


class IsVendorOrAdministratorOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return (
            _is_authenticated(request.user)
            and request.user.role in ('vendor', 'administrator')
        )

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        if request.user.role == 'administrator':
            return True
        return obj.user == request.user
