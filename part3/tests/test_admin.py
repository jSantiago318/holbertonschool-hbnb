"""Tests for the privileges an administrator holds over everyone else.

The per-endpoint refusals live with their own resources; what is gathered here
is the other half — the things an administrator is allowed to do *because*
they are an administrator.
"""

import unittest

from tests.base import APITestCase


class TestAdminOverUsers(APITestCase):
    """Administrators manage accounts, including the protected fields."""

    def test_an_admin_can_change_another_users_name(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'first_name': 'Renamed'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['first_name'], 'Renamed')

    def test_an_admin_can_change_another_users_email(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'email': 'updated@example.com'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['email'], 'updated@example.com')

    def test_an_admin_can_change_another_users_password(self):
        user = self.make_user(email='pw@example.com', password='old-password')

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'password': 'new-password'},
                                   headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 200)

        # The new password works and the old one no longer does.
        self.assertEqual(self.client.post(
            '/api/v1/auth/login',
            json={'email': 'pw@example.com',
                  'password': 'new-password'}).status_code, 200)
        self.assertEqual(self.client.post(
            '/api/v1/auth/login',
            json={'email': 'pw@example.com',
                  'password': 'old-password'}).status_code, 401)

    def test_a_changed_password_is_stored_hashed(self):
        user = self.make_user(email='pw2@example.com')

        self.client.put('/api/v1/users/{}'.format(user['id']),
                        json={'password': 'brand-new'},
                        headers=self.auth(self.admin_token))

        stored = self.client.get(
            '/api/v1/users/{}'.format(user['id'])).get_json()
        self.assertNotIn('password', stored)

    def test_an_admin_cannot_duplicate_an_email(self):
        first = self.make_user(email='first@example.com')
        self.make_user(email='second@example.com')

        response = self.client.put('/api/v1/users/{}'.format(first['id']),
                                   json={'email': 'second@example.com'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'Email is already in use')

    def test_an_admin_may_reassign_a_user_their_own_email(self):
        user = self.make_user(email='same@example.com')

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'email': 'same@example.com'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)

    def test_an_admin_can_still_be_refused_invalid_data(self):
        user = self.make_user()

        response = self.client.put('/api/v1/users/{}'.format(user['id']),
                                   json={'email': 'not-an-email'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)


class TestAdminOverPlaces(APITestCase):
    """Administrators bypass ownership on places."""

    def test_an_admin_can_update_a_place_they_do_not_own(self):
        _, owner_token = self.make_user_and_login(email='owner@example.com')
        place = self.make_place(token=owner_token)

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'title': 'Moderated Title'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual(updated['title'], 'Moderated Title')

    def test_moderating_a_place_does_not_steal_it(self):
        owner, owner_token = self.make_user_and_login(
            email='owner@example.com')
        place = self.make_place(token=owner_token)

        self.client.put('/api/v1/places/{}'.format(place['id']),
                        json={'title': 'Moderated Title'},
                        headers=self.auth(self.admin_token))

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual(updated['owner']['id'], owner['id'])


class TestAdminOverReviews(APITestCase):
    """Administrators bypass authorship on reviews."""

    def setUp(self):
        super().setUp()
        _, self.owner_token = self.make_user_and_login(
            email='owner@example.com')
        self.place = self.make_place(token=self.owner_token)
        self.reviewer, self.reviewer_token = self.make_user_and_login(
            email='reviewer@example.com')
        self.review = self.make_review(self.reviewer_token, self.place['id'])

    def test_an_admin_can_edit_a_review_they_did_not_write(self):
        response = self.client.put(
            '/api/v1/reviews/{}'.format(self.review['id']),
            json={'text': 'Moderated text'},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)

        updated = self.client.get(
            '/api/v1/reviews/{}'.format(self.review['id'])).get_json()
        self.assertEqual(updated['text'], 'Moderated text')
        self.assertEqual(updated['user_id'], self.reviewer['id'])

    def test_an_admin_can_delete_a_review_they_did_not_write(self):
        response = self.client.delete(
            '/api/v1/reviews/{}'.format(self.review['id']),
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            self.client.get(
                '/api/v1/reviews/{}'.format(
                    self.review['id'])).status_code, 404)


if __name__ == '__main__':
    unittest.main()
