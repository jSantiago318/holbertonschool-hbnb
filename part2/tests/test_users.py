"""Tests for ``/api/v1/users``."""

import unittest

from tests.base import APITestCase


class TestUserEndpoints(APITestCase):
    """POST, GET and PUT on the users resource."""

    def test_create_user(self):
        response = self.client.post('/api/v1/users/', json={
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'jane.doe@example.com'
        })
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['first_name'], 'Jane')
        self.assertEqual(body['last_name'], 'Doe')
        self.assertEqual(body['email'], 'jane.doe@example.com')
        self.assertIn('id', body)

    def test_create_user_invalid_data(self):
        response = self.client.post('/api/v1/users/', json={
            'first_name': '',
            'last_name': '',
            'email': 'invalid-email'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_user_invalid_email_format(self):
        response = self.client.post('/api/v1/users/', json={
            'first_name': 'Jane',
            'last_name': 'Doe',
            'email': 'not-an-email'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_user_missing_field(self):
        response = self.client.post('/api/v1/users/', json={
            'first_name': 'Jane',
            'email': 'jane.doe@example.com'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_user_name_too_long(self):
        response = self.client.post('/api/v1/users/', json={
            'first_name': 'a' * 51,
            'last_name': 'Doe',
            'email': 'jane.doe@example.com'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_user_duplicate_email(self):
        self.make_user(email='dup@example.com')
        response = self.client.post('/api/v1/users/', json={
            'first_name': 'Other',
            'last_name': 'Person',
            'email': 'dup@example.com'
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'Email already registered')

    def test_list_users(self):
        self.make_user(email='one@example.com')
        self.make_user(email='two@example.com')

        response = self.client.get('/api/v1/users/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(body), 2)
        self.assertEqual({u['email'] for u in body},
                         {'one@example.com', 'two@example.com'})

    def test_list_users_when_empty(self):
        response = self.client.get('/api/v1/users/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_get_user_by_id(self):
        user = self.make_user()

        response = self.client.get('/api/v1/users/{}'.format(user['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), user)

    def test_get_unknown_user(self):
        response = self.client.get('/api/v1/users/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'User not found')

    def test_update_user(self):
        user = self.make_user()

        response = self.client.put(
            '/api/v1/users/{}'.format(user['id']),
            json={
                'first_name': 'Jane',
                'last_name': 'Doe',
                'email': 'jane.doe@example.com'
            })
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(body['id'], user['id'])
        self.assertEqual(body['first_name'], 'Jane')
        self.assertEqual(body['email'], 'jane.doe@example.com')

    def test_update_user_partially(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': 'Jane'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['first_name'], 'Jane')
        self.assertEqual(response.get_json()['email'], user['email'])

    def test_update_user_keeping_its_own_email(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'email': user['email']})

        self.assertEqual(response.status_code, 200)

    def test_update_user_to_a_taken_email(self):
        first = self.make_user(email='first@example.com')
        self.make_user(email='second@example.com')

        response = self.client.put('/api/v1/users/{}'.format(first['id']),
                                   json={'email': 'second@example.com'})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'Email already registered')

    def test_update_user_invalid_data(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': ''})

        self.assertEqual(response.status_code, 400)

    def test_update_unknown_user(self):
        response = self.client.put('/api/v1/users/does-not-exist',
                                   json={'first_name': 'Jane'})

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
