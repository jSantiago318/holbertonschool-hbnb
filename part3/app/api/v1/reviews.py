"""Review endpoints of the v1 API.

Writing a review requires a token, and the author is always the caller. Two
rules keep reviews meaningful: nobody reviews their own place, and nobody
reviews the same place twice. Editing and deleting are reserved to the author,
or to an administrator.

Reviews are the only entity that supports ``DELETE``.
"""

from flask_jwt_extended import jwt_required
from flask_restx import Namespace, Resource, fields

from app.api.v1.security import (BEARER, UNAUTHORIZED, current_user_id,
                                 may_act_on)
from app.services import facade

api = Namespace('reviews', description='Review operations')

#: Fields a client must supply when registering a review. The author is taken
#: from the token, never from the payload.
REQUIRED_FIELDS = ('text', 'rating', 'place_id')

review_model = api.model('Review', {
    'text': fields.String(required=True, description='Text of the review'),
    'rating': fields.Integer(
        required=True, description='Rating of the place (1-5)'),
    'place_id': fields.String(required=True, description='ID of the place')
})

review_update_model = api.model('ReviewUpdate', {
    'text': fields.String(description='Text of the review'),
    'rating': fields.Integer(description='Rating of the place (1-5)')
})


def serialize_summary(review):
    """Return the short representation used in review listings."""
    return {'id': review.id, 'text': review.text, 'rating': review.rating}


def serialize(review):
    """Return the full public representation of a review."""
    return {
        'id': review.id,
        'text': review.text,
        'rating': review.rating,
        'user_id': review.user.id,
        'place_id': review.place.id
    }


@api.route('/')
class ReviewList(Resource):
    """Collection of reviews."""

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(review_model)
    @api.response(201, 'Review successfully created')
    @api.response(400, 'Invalid input data')
    @api.response(401, 'Missing or invalid token')
    def post(self):
        """Register a new review, written by the authenticated user"""
        review_data = dict(api.payload or {})

        missing = [f for f in REQUIRED_FIELDS if review_data.get(f) is None]
        if missing:
            return {
                'error': 'Missing required field(s): {}'.format(
                    ', '.join(missing))
            }, 400

        author_id = current_user_id()
        place = facade.get_place(review_data['place_id'])
        if not place:
            return {
                'error': 'place_id does not reference an existing place'
            }, 400

        if place.owner.id == author_id:
            return {'error': 'You cannot review your own place'}, 400

        if facade.get_review_by_user_and_place(author_id, place.id):
            return {'error': 'You have already reviewed this place'}, 400

        # The author is whoever holds the token, not whoever the payload says.
        review_data['user_id'] = author_id

        try:
            review = facade.create_review(review_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return serialize(review), 201

    @api.response(200, 'List of reviews retrieved successfully')
    def get(self):
        """Retrieve a list of all reviews"""
        return [serialize_summary(r) for r in facade.get_all_reviews()], 200


@api.route('/<review_id>')
class ReviewResource(Resource):
    """A single review, addressed by id."""

    @api.response(200, 'Review details retrieved successfully')
    @api.response(404, 'Review not found')
    def get(self, review_id):
        """Get review details by ID"""
        review = facade.get_review(review_id)
        if not review:
            return {'error': 'Review not found'}, 404
        return serialize(review), 200

    @api.doc(security=BEARER)
    @jwt_required()
    @api.expect(review_update_model)
    @api.response(200, 'Review updated successfully')
    @api.response(400, 'Invalid input data')
    @api.response(403, 'Unauthorized action')
    @api.response(404, 'Review not found')
    def put(self, review_id):
        """Update a review's information (author or administrator only)"""
        review = facade.get_review(review_id)
        if not review:
            return {'error': 'Review not found'}, 404

        if not may_act_on(review.user.id):
            return UNAUTHORIZED

        # Neither the author nor the place a review belongs to can be moved.
        review_data = dict(api.payload or {})
        review_data.pop('user_id', None)
        review_data.pop('place_id', None)

        try:
            facade.update_review(review_id, review_data)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return {'message': 'Review updated successfully'}, 200

    @api.doc(security=BEARER)
    @jwt_required()
    @api.response(200, 'Review deleted successfully')
    @api.response(403, 'Unauthorized action')
    @api.response(404, 'Review not found')
    def delete(self, review_id):
        """Delete a review (author or administrator only)"""
        review = facade.get_review(review_id)
        if not review:
            return {'error': 'Review not found'}, 404

        if not may_act_on(review.user.id):
            return UNAUTHORIZED

        facade.delete_review(review_id)
        return {'message': 'Review deleted successfully'}, 200
