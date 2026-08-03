"""Tests for ``/api/v1/amenities``."""

import unittest

from tests.base import APITestCase


class TestAmenityEndpoints(APITestCase):
    """POST, GET and PUT on the amenities resource."""

    def test_create_amenity(self):
        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'Wi-Fi'})
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['name'], 'Wi-Fi')
        self.assertIn('id', body)

    def test_create_amenity_empty_name(self):
        response = self.client.post('/api/v1/amenities/', json={'name': ''})
        self.assertEqual(response.status_code, 400)

    def test_create_amenity_missing_name(self):
        response = self.client.post('/api/v1/amenities/', json={})
        self.assertEqual(response.status_code, 400)

    def test_create_amenity_name_too_long(self):
        response = self.client.post('/api/v1/amenities/',
                                    json={'name': 'a' * 51})
        self.assertEqual(response.status_code, 400)

    def test_list_amenities(self):
        self.make_amenity('Wi-Fi')
        self.make_amenity('Air Conditioning')

        response = self.client.get('/api/v1/amenities/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual({a['name'] for a in body},
                         {'Wi-Fi', 'Air Conditioning'})

    def test_list_amenities_when_empty(self):
        response = self.client.get('/api/v1/amenities/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_get_amenity_by_id(self):
        amenity = self.make_amenity()

        response = self.client.get(
            '/api/v1/amenities/{}'.format(amenity['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), amenity)

    def test_get_unknown_amenity(self):
        response = self.client.get('/api/v1/amenities/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Amenity not found')

    def test_update_amenity(self):
        amenity = self.make_amenity()

        response = self.client.put(
            '/api/v1/amenities/{}'.format(amenity['id']),
            json={'name': 'Air Conditioning'})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Amenity updated successfully')

        updated = self.client.get(
            '/api/v1/amenities/{}'.format(amenity['id'])).get_json()
        self.assertEqual(updated['name'], 'Air Conditioning')

    def test_update_amenity_invalid_data(self):
        amenity = self.make_amenity()

        response = self.client.put(
            '/api/v1/amenities/{}'.format(amenity['id']), json={'name': ''})

        self.assertEqual(response.status_code, 400)

    def test_update_unknown_amenity(self):
        response = self.client.put('/api/v1/amenities/does-not-exist',
                                   json={'name': 'Wi-Fi'})

        self.assertEqual(response.status_code, 404)


if __name__ == '__main__':
    unittest.main()
