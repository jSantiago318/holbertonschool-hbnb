"""Place endpoints of the v1 API.

Reading places is public. Creating one requires a token and always records the
caller as the owner; editing one is reserved to that owner, or to an
administrator. ``DELETE`` is not offered.

The reviews of a place live under this namespace
(``GET /api/v1/places/<place_id>/reviews``) so that the route reads as what it
is — a sub-collection of a place.
"""

from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields

from app.api.v1.security import (BEARER, UNAUTHORIZED, current_user_id,
                                 may_act_on)
from app.services import facade

api = Namespace('places', description='Place operations')

#: Fields a client must supply when registering a place. The owner is taken
#: from the token, never from the payload.
REQUIRED_FIELDS = ('title', 'price', 'latitude', 'longitude')

amenity_model = api.model('PlaceAmenity', {
    'id': fields.String(description='Amenity ID'),
    'name': fields.String(description='Name of the amenity')
})

user_model = api.model('PlaceUser', {
    'id': fields.String(description='User ID'),
    'first_name': fields.String(description='First name of the owner'),
    'last_name': fields.String(description='Last name of the owner'),
    'email': fields.String(description='Email of the owner')
})

review_model = api.model('PlaceReview', {
    'id': fields.String(description='Review ID'),
    'text': fields.String(description='Text of the review'),
    'rating': fields.Integer(description='Rating of the place (1-5)'),
    'user_id': fields.String(description='ID of the user')
})

place_model = api.model('Place', {
    'title': fields.String(required=True, description='Title of the place'),
    'description': fields.String(description='Description of the place'),
    'price': fields.Float(required=True, description='Price per night'),
    'latitude': fields.Float(
        required=True, description='Latitude of the place'),
    'longitude': fields.Float(
        required=True, description='Longitude of the place'),
    'amenities': fields.List(
        fields.String, description="List of amenities ID's"),
    'owner': fields.Nested(user_model, description='Owner of the place'),
    'reviews': fields.List(
        fields.Nested(review_model), description='List of reviews')
})


def serialize_summary(place):
    """Return the short representation used in place listings."""
    return {
        'id': place.id,
        'title': place.title,
        'price': place.price,
        'latitude': place.latitude,
        'longitude': place.longitude
    }


def serialize_created(place):
    """Return the flat representation echoed back on creation."""
    return {
        'id': place.id,
        'title': place.title,
        'description': place.description,
        'price': place.price,
        'latitude': place.latitude,
        'longitude': place.longitude,
        'owner_id': place.owner.id
    }


def serialize_detail(place):
    """Return the place with its owner, amenities and reviews expanded."""
    return {
        'id': place.id,
        'title': place.title,
        'description': place.description,
        'price': place.price,
        'latitude': place.latitude,
        'longitude': place.longitude,
        'owner': {
            'id': place.owner.id,
            'first_name': place.owner.first_name,
            'last_name': place.owner.last_name,
            'email': place.owner.email
        },
        'amenities': [
            {'id': amenity.id, 'name': amenity.name}
            for amenity in place.amenities
        ],
        'reviews': [
            {
                'id': review.id,
                'text': review.text,
                'rating': review.rating,
                'user_id': review.user.id
            }
            for review in place.reviews
        ]
    }


@api.route('/')
class PlaceList(Resource):
    """Collection of places."""

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(place_model)
    @api.response(201, 'Place successfully created')
    @api.response(400, 'Invalid input data')
    @api.response(401, 'Missing or invalid token')
    def post(self):
        """Register a new place, owned by the authenticated user"""
        place_data = dict(api.payload or {})

        missing = [f for f in REQUIRED_FIELDS if place_data.get(f) is None]
        if missing:
            return {
                'error': 'Missing required field(s): {}'.format(
                    ', '.join(missing))
            }, 400

        # The owner is whoever holds the token; any owner_id sent by the
        # client is discarded rather than trusted.
        place_data['owner_id'] = current_user_id()

        try:
            place = facade.create_place(place_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return serialize_created(place), 201

    @api.response(200, 'List of places retrieved successfully')
    def get(self):
        """Retrieve a list of all places"""
        return [serialize_summary(p) for p in facade.get_all_places()], 200


@api.route('/<place_id>')
class PlaceResource(Resource):
    """A single place, addressed by id."""

    @api.response(200, 'Place details retrieved successfully')
    @api.response(404, 'Place not found')
    def get(self, place_id):
        """Get place details by ID, including its owner and amenities"""
        place = facade.get_place(place_id)
        if not place:
            return {'error': 'Place not found'}, 404
        return serialize_detail(place), 200

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(place_model)
    @api.response(200, 'Place updated successfully')
    @api.response(400, 'Invalid input data')
    @api.response(403, 'Unauthorized action')
    @api.response(404, 'Place not found')
    def put(self, place_id):
        """Update a place's information (owner or administrator only)"""
        place = facade.get_place(place_id)
        if not place:
            return {'error': 'Place not found'}, 404

        if not may_act_on(place.owner.id):
            return UNAUTHORIZED

        # Ownership is not transferable through this endpoint.
        place_data = dict(api.payload or {})
        place_data.pop('owner_id', None)

        try:
            facade.update_place(place_id, place_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return {'message': 'Place updated successfully'}, 200


@api.route('/<place_id>/reviews')
class PlaceReviewList(Resource):
    """The reviews written about one place."""

    @api.response(200, 'List of reviews for the place retrieved successfully')
    @api.response(404, 'Place not found')
    def get(self, place_id):
        """Get all reviews for a specific place"""
        reviews = facade.get_reviews_by_place(place_id)
        if reviews is None:
            return {'error': 'Place not found'}, 404
        return [
            {'id': r.id, 'text': r.text, 'rating': r.rating} for r in reviews
        ], 200
