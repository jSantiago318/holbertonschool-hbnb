"""Amenity endpoints of the v1 API.

``DELETE`` is deliberately absent: amenities are never removed in Part 2.
"""

from flask_restx import Namespace, Resource, fields

from app.services import facade

api = Namespace('amenities', description='Amenity operations')

amenity_model = api.model('Amenity', {
    'name': fields.String(required=True, description='Name of the amenity')
})


def serialize(amenity):
    """Return the public representation of an amenity."""
    return {'id': amenity.id, 'name': amenity.name}


@api.route('/')
class AmenityList(Resource):
    """Collection of amenities."""

    @api.expect(amenity_model, validate=True)
    @api.response(201, 'Amenity successfully created')
    @api.response(400, 'Invalid input data')
    def post(self):
        """Register a new amenity"""
        try:
            amenity = facade.create_amenity(api.payload)
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400
        return serialize(amenity), 201

    @api.response(200, 'List of amenities retrieved successfully')
    def get(self):
        """Retrieve a list of all amenities"""
        return [serialize(a) for a in facade.get_all_amenities()], 200


@api.route('/<amenity_id>')
class AmenityResource(Resource):
    """A single amenity, addressed by id."""

    @api.response(200, 'Amenity details retrieved successfully')
    @api.response(404, 'Amenity not found')
    def get(self, amenity_id):
        """Get amenity details by ID"""
        amenity = facade.get_amenity(amenity_id)
        if not amenity:
            return {'error': 'Amenity not found'}, 404
        return serialize(amenity), 200

    @api.expect(amenity_model)
    @api.response(200, 'Amenity updated successfully')
    @api.response(404, 'Amenity not found')
    @api.response(400, 'Invalid input data')
    def put(self, amenity_id):
        """Update an amenity's information"""
        if not facade.get_amenity(amenity_id):
            return {'error': 'Amenity not found'}, 404

        try:
            facade.update_amenity(amenity_id, api.payload or {})
        except (TypeError, ValueError) as error:
            return {'error': str(error)}, 400

        return {'message': 'Amenity updated successfully'}, 200
