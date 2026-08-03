"""User endpoints of the v1 API.

``DELETE`` is deliberately absent: users are never removed in Part 2.
"""

from flask_restx import Namespace, Resource, fields

from app.services import facade

api = Namespace('users', description='User operations')

user_model = api.model('User', {
    'first_name': fields.String(
        required=True, description='First name of the user'),
    'last_name': fields.String(
        required=True, description='Last name of the user'),
    'email': fields.String(required=True, description='Email of the user')
})


def serialize(user):
    """Return the public representation of a user."""
    return {
        'id': user.id,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'email': user.email
    }


@api.route('/')
class UserList(Resource):
    """Collection of users."""

    @api.expect(user_model, validate=True)
    @api.response(201, 'User successfully created')
    @api.response(400, 'Email already registered')
    @api.response(400, 'Invalid input data')
    def post(self):
        """Register a new user"""
        user_data = api.payload

        if facade.get_user_by_email(user_data.get('email')):
            return {'error': 'Email already registered'}, 400

        try:
            new_user = facade.create_user(user_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return serialize(new_user), 201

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

    @api.expect(user_model)
    @api.response(200, 'User updated successfully')
    @api.response(404, 'User not found')
    @api.response(400, 'Invalid input data')
    def put(self, user_id):
        """Update a user's information"""
        user = facade.get_user(user_id)
        if not user:
            return {'error': 'User not found'}, 404

        user_data = api.payload or {}

        # A user may keep their own email, but may not take someone else's.
        owner_of_email = facade.get_user_by_email(user_data.get('email'))
        if owner_of_email and owner_of_email.id != user_id:
            return {'error': 'Email already registered'}, 400

        try:
            updated_user = facade.update_user(user_id, user_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return serialize(updated_user), 200
