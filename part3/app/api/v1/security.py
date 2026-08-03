"""Helpers the v1 endpoints share for reading the caller's JWT.

Keeping these in one place means the authorisation rules read the same way
everywhere: ``if not is_admin() and owner_id != current_user_id()``.
"""

from flask_jwt_extended import get_jwt, get_jwt_identity

#: Swagger tag marking an endpoint as needing the Authorization header.
BEARER = 'Bearer'

#: Bodies returned when a caller is refused.
UNAUTHORIZED = ({'error': 'Unauthorized action'}, 403)
ADMIN_ONLY = ({'error': 'Admin privileges required'}, 403)


def current_user_id():
    """Return the id of the authenticated user, as carried by the token."""
    return get_jwt_identity()


def is_admin():
    """Return ``True`` when the caller's token carries the admin claim."""
    return bool(get_jwt().get('is_admin', False))


def may_act_on(owner_id):
    """Return ``True`` if the caller owns ``owner_id`` or is an administrator.

    Administrators bypass every ownership check, which is what lets them edit
    any place or review.
    """
    return is_admin() or owner_id == current_user_id()
