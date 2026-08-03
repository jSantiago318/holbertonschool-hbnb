"""Tests for ``/api/v1/amenities``."""

import unittest

from tests.base import APITestCase


class TestAmenityEndpoints(APITestCase):
    """Reading is public; writing is administrator work."""

    def test_admin_can_create_an_amenity(self):
        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'Wi-Fi'},
                                    headers=self.auth(self.admin_token))
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['name'], 'Wi-Fi')
        self.assertIn('id', body)

    def test_a_regular_user_cannot_create_an_amenity(self):
        _, token = self.make_user_and_login()

        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'Wi-Fi'},
                                    headers=self.auth(token))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'],
                         'Admin privileges required')

    def test_an_anonymous_caller_cannot_create_an_amenity(self):
        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'Wi-Fi'})
        self.assertEqual(response.status_code, 401)

    def test_duplicate_name_is_rejected(self):
        self.make_amenity('Wi-Fi')

        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'Wi-Fi'},
                                    headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)

    def test_empty_name_is_rejected(self):
        response = self.client.post('/api/v1/amenities/', json={'name': ''},
                                    headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 400)

    def test_missing_name_is_rejected(self):
        response = self.client.post('/api/v1/amenities/', json={},
                                    headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 400)

    def test_name_over_fifty_characters_is_rejected(self):
        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'a' * 51},
                                    headers=self.auth(self.admin_token))
        self.assertEqual(response.status_code, 400)

    # --- public reads --------------------------------------------------

    def test_anyone_can_list_amenities(self):
        self.make_amenity('Wi-Fi')
        self.make_amenity('Air Conditioning')

        response = self.client.get('/api/v1/amenities/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual({a['name'] for a in response.get_json()},
                         {'Wi-Fi', 'Air Conditioning'})

    def test_list_amenities_when_empty(self):
        response = self.client.get('/api/v1/amenities/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_anyone_can_read_an_amenity(self):
        amenity = self.make_amenity()

        response = self.client.get(
            '/api/v1/amenities/{}'.format(amenity['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), amenity)

    def test_get_unknown_amenity(self):
        response = self.client.get('/api/v1/amenities/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Amenity not found')

    # --- updates -------------------------------------------------------

    def test_admin_can_update_an_amenity(self):
        amenity = self.make_amenity()

        response = self.client.put(
            '/api/v1/amenities/{}'.format(amenity['id']),
            json={'name': 'Air Conditioning'},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Amenity updated successfully')

        updated = self.client.get(
            '/api/v1/amenities/{}'.format(amenity['id'])).get_json()
        self.assertEqual(updated['name'], 'Air Conditioning')

    def test_a_regular_user_cannot_update_an_amenity(self):
        amenity = self.make_amenity()
        _, token = self.make_user_and_login()

        response = self.client.put(
            '/api/v1/amenities/{}'.format(amenity['id']),
            json={'name': 'Hacked'}, headers=self.auth(token))

        self.assertEqual(response.status_code, 403)

    def test_invalid_update_is_rejected(self):
        amenity = self.make_amenity()

        response = self.client.put(
            '/api/v1/amenities/{}'.format(amenity['id']), json={'name': ''},
            headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 400)

    def test_update_of_an_unknown_amenity(self):
        response = self.client.put('/api/v1/amenities/does-not-exist',
                                   json={'name': 'Wi-Fi'},
                                   headers=self.auth(self.admin_token))

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
