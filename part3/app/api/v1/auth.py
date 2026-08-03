"""Authentication endpoints of the v1 API.

This namespace mounts at ``/api/v1``, so its routes are ``/api/v1/auth/login``
and ``/api/v1/protected``.
"""

from flask_jwt_extended import (create_access_token, get_jwt,
                                get_jwt_identity, jwt_required)
from flask_restx import Namespace, Resource, fields

from app.api.v1.security import BEARER
from app.services import facade

api = Namespace('auth', description='Authentication operations')

login_model = api.model('Login', {
    'email': fields.String(required=True, description='User email'),
    'password': fields.String(required=True, description='User password')
})


@api.route('/auth/login')
class Login(Resource):
    """Exchange credentials for a JWT."""

    @api.expect(login_model, validate=True)
    @api.response(200, 'Login successful, access token returned')
    @api.response(401, 'Invalid credentials')
    def post(self):
        """Authenticate user and return a JWT token"""
        credentials = api.payload or {}

        user = facade.get_user_by_email(credentials.get('email'))
        if not user or not user.verify_password(credentials.get('password')):
            # The same answer for an unknown email and a wrong password, so
            # the endpoint cannot be used to discover who is registered.
            return {'error': 'Invalid credentials'}, 401

        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={'is_admin': user.is_admin}
        )
        return {'access_token': access_token}, 200


@api.route('/protected')
class ProtectedResource(Resource):
    """Minimal endpoint for checking that a token is accepted."""

    @api.doc(security=BEARER)
    @jwt_required()
    @api.response(200, 'Token accepted')
    @api.response(401, 'Missing or invalid token')
    def get(self):
        """A protected endpoint that requires a valid JWT token"""
        current_user = get_jwt_identity()
        return {
            'message': 'Hello, user {}'.format(current_user),
            'is_admin': bool(get_jwt().get('is_admin', False))
        }, 200
