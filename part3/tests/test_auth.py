"""Tests for ``/api/v1/auth/login`` and ``/api/v1/protected``."""

import unittest

from tests.base import ADMIN_EMAIL, ADMIN_PASSWORD, APITestCase


class TestLogin(APITestCase):
    """Exchanging credentials for a token."""

    def test_login_returns_a_token(self):
        response = self.client.post('/api/v1/auth/login', json={
            'email': ADMIN_EMAIL, 'password': ADMIN_PASSWORD})

        self.assertEqual(response.status_code, 200)
        self.assertIn('access_token', response.get_json())

    def test_login_with_a_wrong_password(self):
        response = self.client.post('/api/v1/auth/login', json={
            'email': ADMIN_EMAIL, 'password': 'not-the-password'})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()['error'], 'Invalid credentials')

    def test_login_with_an_unknown_email(self):
        response = self.client.post('/api/v1/auth/login', json={
            'email': 'nobody@example.com', 'password': 'password123'})

        self.assertEqual(response.status_code, 401)

    def test_unknown_email_and_wrong_password_are_indistinguishable(self):
        """The endpoint must not reveal which accounts exist."""
        wrong_password = self.client.post('/api/v1/auth/login', json={
            'email': ADMIN_EMAIL, 'password': 'nope'})
        unknown_email = self.client.post('/api/v1/auth/login', json={
            'email': 'nobody@example.com', 'password': 'nope'})

        self.assertEqual(wrong_password.status_code,
                         unknown_email.status_code)
        self.assertEqual(wrong_password.get_json(), unknown_email.get_json())

    def test_login_requires_both_fields(self):
        response = self.client.post('/api/v1/auth/login',
                                    json={'email': ADMIN_EMAIL})
        self.assertEqual(response.status_code, 400)

    def test_a_registered_user_can_log_in(self):
        user = self.make_user(email='login@example.com', password='s3cret!!')

        response = self.client.post('/api/v1/auth/login', json={
            'email': 'login@example.com', 'password': 's3cret!!'})

        self.assertEqual(response.status_code, 200)
        self.assertIn('access_token', response.get_json())
        self.assertEqual(user['email'], 'login@example.com')


class TestProtectedEndpoint(APITestCase):
    """The sample endpoint guarded by ``@jwt_required()``."""

    def test_valid_token_is_accepted(self):
        response = self.client.get('/api/v1/protected',
                                   headers=self.auth(self.admin_token))
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(body['message'],
                         'Hello, user {}'.format(self.admin_id))
        self.assertIs(body['is_admin'], True)

    def test_a_regular_user_carries_no_admin_claim(self):
        _, token = self.make_user_and_login()

        response = self.client.get('/api/v1/protected',
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 200)
        self.assertIs(response.get_json()['is_admin'], False)

    def test_missing_token_is_rejected(self):
        self.assertEqual(self.client.get('/api/v1/protected').status_code, 401)

    def test_malformed_token_is_rejected(self):
        response = self.client.get('/api/v1/protected',
                                   headers=self.auth('not-a-real-token'))
        self.assertIn(response.status_code, (401, 422))


if __name__ == '__main__':
    unittest.main()
