"""Shared fixtures for the endpoint tests."""

import unittest

from app import create_app
from app.services import facade


class APITestCase(unittest.TestCase):
    """Base class giving each test a fresh client over empty repositories."""

    def setUp(self):
        app = create_app()
        app.config['TESTING'] = True
        self.client = app.test_client()
        # The facade is a process-wide singleton, so without this reset each
        # test would observe the objects created by the previous ones.
        facade.reset()

    # ------------------------------------------------------------------
    # Fixtures — each helper returns the created object's representation
    # ------------------------------------------------------------------

    def make_user(self, **overrides):
        """Register a user through the API."""
        payload = {
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'john.doe@example.com'
        }
        payload.update(overrides)
        response = self.client.post('/api/v1/users/', json=payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def make_amenity(self, name='Wi-Fi'):
        """Register an amenity through the API."""
        response = self.client.post('/api/v1/amenities/', json={'name': name})
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def make_place(self, owner_id=None, **overrides):
        """Register a place through the API, creating an owner if needed."""
        if owner_id is None:
            owner_id = self.make_user()['id']
        payload = {
            'title': 'Cozy Apartment',
            'description': 'A nice place to stay',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': owner_id
        }
        payload.update(overrides)
        response = self.client.post('/api/v1/places/', json=payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def make_review(self, place_id=None, user_id=None, **overrides):
        """Register a review, creating its place and author if needed."""
        if user_id is None:
            user_id = self.make_user(email='reviewer@example.com')['id']
        if place_id is None:
            place_id = self.make_place()['id']
        payload = {
            'text': 'Great stay!',
            'rating': 5,
            'user_id': user_id,
            'place_id': place_id
        }
        payload.update(overrides)
        response = self.client.post('/api/v1/reviews/', json=payload)
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()
