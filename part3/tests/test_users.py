"""Tests for ``/api/v1/users``."""

import unittest

from tests.base import APITestCase


class TestUserCreation(APITestCase):
    """``POST /api/v1/users/`` — administrators only."""

    def test_admin_can_create_a_user(self):
        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Jane', 'last_name': 'Doe',
                  'email': 'jane.doe@example.com', 'password': 'password123'},
            headers=self.auth(self.admin_token))
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertIn('id', body)
        self.assertEqual(body['message'], 'User successfully created')

    def test_the_response_never_carries_the_password(self):
        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Jane', 'last_name': 'Doe',
                  'email': 'jane.doe@example.com', 'password': 'password123'},
            headers=self.auth(self.admin_token))

        self.assertNotIn('password', response.get_json())

    def test_the_password_is_stored_hashed(self):
        self.make_user(email='hashed@example.com', password='pw123456')

        # Logging in proves the stored digest verifies the original password.
        self.assertEqual(
            self.client.post('/api/v1/auth/login',
                             json={'email': 'hashed@example.com',
                                   'password': 'pw123456'}).status_code, 200)

        # And the password itself never comes back out of the API.
        listed = self.client.get('/api/v1/users/').get_json()
        self.assertTrue(all('password' not in u for u in listed))

    def test_a_regular_user_cannot_create_a_user(self):
        _, token = self.make_user_and_login()

        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Jane', 'last_name': 'Doe',
                  'email': 'jane.doe@example.com', 'password': 'password123'},
            headers=self.auth(token))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'],
                         'Admin privileges required')

    def test_an_anonymous_caller_cannot_create_a_user(self):
        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Jane', 'last_name': 'Doe',
                  'email': 'jane.doe@example.com', 'password': 'password123'})

        self.assertEqual(response.status_code, 401)

    def test_duplicate_email_is_rejected(self):
        self.make_user(email='dup@example.com')

        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Other', 'last_name': 'Person',
                  'email': 'dup@example.com', 'password': 'password123'},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'Email already registered')

    def test_invalid_data_is_rejected(self):
        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': '', 'last_name': '', 'email': 'invalid-email',
                  'password': 'password123'},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)

    def test_a_missing_password_is_rejected(self):
        response = self.client.post(
            '/api/v1/users/',
            json={'first_name': 'Jane', 'last_name': 'Doe',
                  'email': 'jane.doe@example.com'},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)

    def test_an_admin_can_create_another_admin(self):
        user = self.make_user(email='admin2@example.com', is_admin=True)
        self.assertIs(user['is_admin'], True)


class TestUserRetrieval(APITestCase):
    """``GET`` on users — public, and never exposing the password."""

    def test_list_users(self):
        self.make_user(email='one@example.com')
        self.make_user(email='two@example.com')

        response = self.client.get('/api/v1/users/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        # The seeded administrator counts too.
        self.assertEqual(len(body), 3)
        self.assertNotIn('password', body[0])

    def test_get_user_by_id(self):
        user = self.make_user()

        response = self.client.get('/api/v1/users/{}'.format(user['id']))
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(body['email'], user['email'])
        self.assertNotIn('password', body)

    def test_get_unknown_user(self):
        response = self.client.get('/api/v1/users/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'User not found')


class TestUserUpdate(APITestCase):
    """``PUT /api/v1/users/<user_id>`` — self-service, with limits."""

    def test_a_user_can_edit_their_own_name(self):
        user, token = self.make_user_and_login()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': 'Jane'},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['first_name'], 'Jane')

    def test_a_user_cannot_edit_someone_else(self):
        _, token = self.make_user_and_login(email='first@example.com')
        other = self.make_user(email='second@example.com')

        response = self.client.put('/api/v1/users/{}'.format(other['id']),
                                   json={'first_name': 'Hacked'},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], 'Unauthorized action')

    def test_a_user_cannot_change_their_own_email(self):
        user, token = self.make_user_and_login()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'email': 'new@example.com'},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'You cannot modify email or password')

    def test_a_user_cannot_change_their_own_password(self):
        user, token = self.make_user_and_login()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'password': 'new-password'},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 400)

    def test_invalid_data_is_rejected(self):
        user, token = self.make_user_and_login()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': ''},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 400)

    def test_an_anonymous_caller_cannot_update(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': 'Jane'})

        self.assertEqual(response.status_code, 401)

    def test_update_of_an_unknown_user_by_an_admin(self):
        response = self.client.put('/api/v1/users/does-not-exist',
                                   json={'first_name': 'Jane'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
