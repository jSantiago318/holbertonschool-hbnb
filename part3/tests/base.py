"""Shared fixtures for the Part 3 tests.

Every test runs against a throwaway in-memory database that is created in
``setUp`` and dropped in ``tearDown``, so no test can see another's rows.
"""

import unittest

from app import create_app, db
from app.models.user import User

#: Mirrors the administrator seeded by sql/seed.sql.
ADMIN_EMAIL = 'admin@hbnb.io'
ADMIN_PASSWORD = 'admin1234'


class ModelTestCase(unittest.TestCase):
    """Base class for tests that exercise the models without the API.

    An application context is still needed: the models reach for ``db`` and
    ``bcrypt``, both of which are bound to an application.
    """

    def setUp(self):
        self.app = create_app('config.TestingConfig')
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()


class APITestCase(ModelTestCase):
    """Base class giving each test a client, an empty database and an admin.

    Registering a user is an administrator action, so the suite bootstraps the
    same way the real system does: the first administrator is written straight
    to the database, exactly as ``sql/seed.sql`` does it.
    """

    def setUp(self):
        super().setUp()
        self.client = self.app.test_client()

        admin = User(first_name='Admin', last_name='HBnB', email=ADMIN_EMAIL,
                     password=ADMIN_PASSWORD, is_admin=True)
        db.session.add(admin)
        db.session.commit()

        self.admin_id = admin.id
        self.admin_token = self.login(ADMIN_EMAIL, ADMIN_PASSWORD)

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    def login(self, email, password):
        """Return an access token for those credentials."""
        response = self.client.post(
            '/api/v1/auth/login', json={'email': email, 'password': password})
        self.assertEqual(response.status_code, 200, response.get_json())
        return response.get_json()['access_token']

    @staticmethod
    def auth(token):
        """Return the Authorization header carrying ``token``."""
        return {'Authorization': 'Bearer {}'.format(token)}

    # ------------------------------------------------------------------
    # Fixtures — each helper returns the created object's representation
    # ------------------------------------------------------------------

    def make_user(self, **overrides):
        """Register a user as the administrator.

        The returned mapping carries the plaintext ``password`` alongside the
        stored fields, so the caller can log the user in afterwards.
        """
        payload = {
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'john.doe@example.com',
            'password': 'password123'
        }
        payload.update(overrides)

        response = self.client.post('/api/v1/users/', json=payload,
                                    headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 201, response.get_json())

        # Creation answers with the id alone, so read the rest back.
        user_id = response.get_json()['id']
        user = self.client.get('/api/v1/users/{}'.format(user_id)).get_json()
        user['password'] = payload['password']
        return user

    def make_user_and_login(self, **overrides):
        """Register a user and return ``(representation, token)``."""
        user = self.make_user(**overrides)
        return user, self.login(user['email'], user['password'])

    def make_amenity(self, name='Wi-Fi'):
        """Register an amenity as the administrator."""
        response = self.client.post('/api/v1/amenities/', json={'name': name},
                                    headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def make_place(self, token=None, **overrides):
        """Register a place owned by whoever holds ``token``."""
        payload = {
            'title': 'Cozy Apartment',
            'description': 'A nice place to stay',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194
        }
        payload.update(overrides)

        response = self.client.post(
            '/api/v1/places/', json=payload,
            headers=self.auth(token or self.admin_token))
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def make_review(self, token, place_id, **overrides):
        """Register a review of ``place_id``, written by the token holder."""
        payload = {'text': 'Great stay!', 'rating': 5, 'place_id': place_id}
        payload.update(overrides)

        response = self.client.post('/api/v1/reviews/', json=payload,
                                    headers=self.auth(token))
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()
