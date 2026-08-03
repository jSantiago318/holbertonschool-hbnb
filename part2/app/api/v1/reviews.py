"""Review endpoints of the v1 API.

Reviews are the only entity that supports ``DELETE`` in Part 2.
"""

from flask_restx import Namespace, Resource, fields

from app.services import facade

api = Namespace('reviews', description='Review operations')

#: Fields a client must supply when registering a review.
REQUIRED_FIELDS = ('text', 'rating', 'user_id', 'place_id')

review_model = api.model('Review', {
    'text': fields.String(required=True, description='Text of the review'),
    'rating': fields.Integer(
        required=True, description='Rating of the place (1-5)'),
    'user_id': fields.String(required=True, description='ID of the user'),
    'place_id': fields.String(required=True, description='ID of the place')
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

    @api.expect(review_model)
    @api.response(201, 'Review successfully created')
    @api.response(400, 'Invalid input data')
    def post(self):
        """Register a new review"""
        review_data = api.payload or {}

        missing = [f for f in REQUIRED_FIELDS if review_data.get(f) is None]
        if missing:
            return {
                'error': 'Missing required field(s): {}'.format(
                    ', '.join(missing))
            }, 400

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

    @api.expect(review_model)
    @api.response(200, 'Review updated successfully')
    @api.response(404, 'Review not found')
    @api.response(400, 'Invalid input data')
    def put(self, review_id):
        """Update a review's information"""
        if not facade.get_review(review_id):
            return {'error': 'Review not found'}, 404

        try:
            facade.update_review(review_id, api.payload or {})
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return {'message': 'Review updated successfully'}, 200

    @api.response(200, 'Review deleted successfully')
    @api.response(404, 'Review not found')
    def delete(self, review_id):
        """Delete a review"""
        if not facade.delete_review(review_id):
            return {'error': 'Review not found'}, 404
        return {'message': 'Review deleted successfully'}, 200
