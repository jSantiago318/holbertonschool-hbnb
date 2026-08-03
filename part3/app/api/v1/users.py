"""User endpoints of the v1 API.

Creating and editing users is administrator territory, with one exception: a
signed-in user may edit their own profile, but not their email or password.
``DELETE`` is not offered.
"""

from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields

from app.api.v1.security import (ADMIN_ONLY, BEARER, UNAUTHORIZED,
                                 current_user_id, is_admin)
from app.services import facade

api = Namespace('users', description='User operations')

user_model = api.model('User', {
    'first_name': fields.String(
        required=True, description='First name of the user'),
    'last_name': fields.String(
        required=True, description='Last name of the user'),
    'email': fields.String(required=True, description='Email of the user'),
    'password': fields.String(
        required=True, description='Password of the user'),
    'is_admin': fields.Boolean(
        required=False, description='Grant administrator privileges')
})

user_update_model = api.model('UserUpdate', {
    'first_name': fields.String(description='First name of the user'),
    'last_name': fields.String(description='Last name of the user'),
    'email': fields.String(description='Email of the user (admins only)'),
    'password': fields.String(description='Password of the user (admins only)')
})

#: Fields a regular user is not allowed to change on their own account.
RESTRICTED_FIELDS = ('email', 'password')


def serialize(user):
    """Return the public representation of a user — never the password."""
    return {
        'id': user.id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email,
        'is_admin': user.is_admin
    }


@api.route('/')
class UserList(Resource):
    """Collection of users."""

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(user_model, validate=True)
    @api.response(201, 'User successfully created')
    @api.response(400, 'Email already registered or invalid input data')
    @api.response(403, 'Admin privileges required')
    def post(self):
        """Register a new user (administrators only)"""
        if not is_admin():
            return ADMIN_ONLY

        user_data = api.payload or {}

        if facade.get_user_by_email(user_data.get('email')):
            return {'error': 'Email already registered'}, 400

        try:
            new_user = facade.create_user(user_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return {
            'id': new_user.id,
            'message': 'User successfully created'
        }, 201

    @api.response(200, 'List of users retrieved successfully')
    def get(self):
        """Retrieve the list of all users"""
        return [serialize(user) for user in facade.get_all_users()], 200


@api.route('/<user_id>')
class UserResource(Resource):
    """A single user, addressed by id."""

    @api.response(200, 'User details retrieved successfully')
    @api.response(404, 'User not found')
    def get(self, user_id):
        """Get user details by ID"""
        user = facade.get_user(user_id)
        if not user:
            return {'error': 'User not found'}, 404
        return serialize(user), 200

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(user_update_model)
    @api.response(200, 'User updated successfully')
    @api.response(400, 'Invalid input data')
    @api.response(403, 'Unauthorized action')
    @api.response(404, 'User not found')
    def put(self, user_id):
        """Update a user's information

        Regular users may edit only their own profile, and may not touch their
        email or password. Administrators may edit anyone, including those two
        fields.
        """
        user_data = api.payload or {}
        admin = is_admin()

        if not admin:
            if user_id != current_user_id():
                return UNAUTHORIZED
            if any(field in user_data for field in RESTRICTED_FIELDS):
                return {'error': 'You cannot modify email or password'}, 400

        user = facade.get_user(user_id)
        if not user:
            return {'error': 'User not found'}, 404

        # Only an administrator reaches here with an email to change.
        if 'email' in user_data:
            owner_of_email = facade.get_user_by_email(user_data['email'])
            if owner_of_email and owner_of_email.id != user_id:
                return {'error': 'Email is already in use'}, 400

        try:
            updated_user = facade.update_user(user_id, user_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return serialize(updated_user), 200
