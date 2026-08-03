"""Tests for ``/api/v1/places``."""

import unittest

from tests.base import APITestCase


class TestPlaceEndpoints(APITestCase):
    """POST, GET and PUT on the places resource."""

    def test_create_place(self):
        owner = self.make_user()

        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment',
            'description': 'A nice place to stay',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': owner['id']
        })
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['title'], 'Cozy Apartment')
        self.assertEqual(body['price'], 100.0)
        self.assertEqual(body['owner_id'], owner['id'])
        self.assertIn('id', body)

    def test_create_place_with_amenities(self):
        owner = self.make_user()
        wifi = self.make_amenity('Wi-Fi')
        ac = self.make_amenity('Air Conditioning')

        place = self.make_place(owner_id=owner['id'],
                                amenities=[wifi['id'], ac['id']])
        detail = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()

        self.assertEqual({a['name'] for a in detail['amenities']},
                         {'Wi-Fi', 'Air Conditioning'})

    def test_create_place_unknown_owner(self):
        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': 'does-not-exist'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_place_unknown_amenity(self):
        owner = self.make_user()

        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': owner['id'],
            'amenities': ['does-not-exist']
        })
        self.assertEqual(response.status_code, 400)

    def test_create_place_missing_required_fields(self):
        response = self.client.post('/api/v1/places/',
                                    json={'title': 'Cozy Apartment'})
        self.assertEqual(response.status_code, 400)

    def test_create_place_empty_title(self):
        owner = self.make_user()

        response = self.client.post('/api/v1/places/', json={
            'title': '',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': owner['id']
        })
        self.assertEqual(response.status_code, 400)

    def test_create_place_rejects_non_positive_price(self):
        owner = self.make_user()
        for price in (0, -50.0):
            with self.subTest(price=price):
                response = self.client.post('/api/v1/places/', json={
                    'title': 'Cozy Apartment',
                    'price': price,
                    'latitude': 37.7749,
                    'longitude': -122.4194,
                    'owner_id': owner['id']
                })
                self.assertEqual(response.status_code, 400)

    def test_create_place_rejects_out_of_range_coordinates(self):
        owner = self.make_user()
        out_of_range = (
            ('latitude', 91.0), ('latitude', -91.0),
            ('longitude', 181.0), ('longitude', -181.0)
        )
        for field, value in out_of_range:
            with self.subTest(field=field, value=value):
                payload = {
                    'title': 'Cozy Apartment',
                    'price': 100.0,
                    'latitude': 37.7749,
                    'longitude': -122.4194,
                    'owner_id': owner['id']
                }
                payload[field] = value
                response = self.client.post('/api/v1/places/', json=payload)
                self.assertEqual(response.status_code, 400)

    def test_create_place_accepts_boundary_coordinates(self):
        owner = self.make_user()
        place = self.make_place(owner_id=owner['id'],
                                latitude=90.0, longitude=-180.0)
        self.assertIn('id', place)

    def test_list_places(self):
        owner = self.make_user()
        self.make_place(owner_id=owner['id'])
        self.make_place(owner_id=owner['id'], title='Luxury Condo')

        response = self.client.get('/api/v1/places/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(body), 2)
        self.assertEqual({p['title'] for p in body},
                         {'Cozy Apartment', 'Luxury Condo'})
        # The listing stays short: only id, title and coordinates.
        self.assertEqual(set(body[0]), {'id', 'title', 'latitude',
                                        'longitude'})

    def test_get_place_expands_owner_amenities_and_reviews(self):
        owner = self.make_user()
        wifi = self.make_amenity('Wi-Fi')
        place = self.make_place(owner_id=owner['id'], amenities=[wifi['id']])
        reviewer = self.make_user(email='reviewer@example.com')
        self.make_review(place_id=place['id'], user_id=reviewer['id'])

        response = self.client.get('/api/v1/places/{}'.format(place['id']))
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(body['owner']['id'], owner['id'])
        self.assertEqual(body['owner']['first_name'], owner['first_name'])
        self.assertEqual(body['owner']['email'], owner['email'])
        self.assertEqual(body['amenities'], [{'id': wifi['id'],
                                              'name': 'Wi-Fi'}])
        self.assertEqual(len(body['reviews']), 1)
        self.assertEqual(body['reviews'][0]['user_id'], reviewer['id'])

    def test_get_unknown_place(self):
        response = self.client.get('/api/v1/places/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Place not found')

    def test_update_place(self):
        place = self.make_place()

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={
                                       'title': 'Luxury Condo',
                                       'description': 'An upscale place',
                                       'price': 200.0
                                   })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Place updated successfully')

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual(updated['title'], 'Luxury Condo')
        self.assertEqual(updated['price'], 200.0)

    def test_update_place_amenities(self):
        wifi = self.make_amenity('Wi-Fi')
        parking = self.make_amenity('Parking')
        place = self.make_place(amenities=[wifi['id']])

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'amenities': [parking['id']]})
        self.assertEqual(response.status_code, 200)

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual([a['name'] for a in updated['amenities']],
                         ['Parking'])

    def test_update_place_invalid_data(self):
        place = self.make_place()

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'latitude': 200.0})

        self.assertEqual(response.status_code, 400)

    def test_update_place_unknown_owner(self):
        place = self.make_place()

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'owner_id': 'does-not-exist'})

        self.assertEqual(response.status_code, 400)

    def test_update_unknown_place(self):
        response = self.client.put('/api/v1/places/does-not-exist',
                                   json={'title': 'Luxury Condo'})

        self.assertEqual(response.status_code, 404)


class TestPlaceReviewsEndpoint(APITestCase):
    """``GET /api/v1/places/<place_id>/reviews``."""

    def test_list_reviews_of_a_place(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')
        self.make_review(place_id=place['id'], user_id=reviewer['id'])
        self.make_review(place_id=place['id'], user_id=reviewer['id'],
                         text='Very comfortable and clean.', rating=4)

        response = self.client.get(
            '/api/v1/places/{}/reviews'.format(place['id']))
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual({r['text'] for r in body},
                         {'Great stay!', 'Very comfortable and clean.'})

    def test_list_reviews_of_a_place_without_any(self):
        place = self.make_place()

        response = self.client.get(
            '/api/v1/places/{}/reviews'.format(place['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_list_reviews_of_an_unknown_place(self):
        response = self.client.get('/api/v1/places/does-not-exist/reviews')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Place not found')


if __name__ == '__main__':
    unittest.main()
