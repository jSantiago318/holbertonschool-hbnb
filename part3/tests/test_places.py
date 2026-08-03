"""Tests for ``/api/v1/places``."""

import unittest

from tests.base import APITestCase


class TestPlaceCreation(APITestCase):
    """``POST /api/v1/places/`` — any authenticated user."""

    def test_an_authenticated_user_can_create_a_place(self):
        user, token = self.make_user_and_login()

        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment',
            'description': 'A nice place to stay',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194
        }, headers=self.auth(token))
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['title'], 'Cozy Apartment')
        self.assertEqual(body['owner_id'], user['id'])

    def test_the_owner_is_taken_from_the_token_not_the_payload(self):
        user, token = self.make_user_and_login()
        other = self.make_user(email='other@example.com')

        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment',
            'price': 100.0,
            'latitude': 37.7749,
            'longitude': -122.4194,
            'owner_id': other['id']          # must be ignored
        }, headers=self.auth(token))

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()['owner_id'], user['id'])

    def test_an_anonymous_caller_cannot_create_a_place(self):
        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment', 'price': 100.0,
            'latitude': 37.7749, 'longitude': -122.4194})

        self.assertEqual(response.status_code, 401)

    def test_missing_required_fields(self):
        _, token = self.make_user_and_login()

        response = self.client.post('/api/v1/places/',
                                    json={'title': 'Cozy Apartment'},
                                    headers=self.auth(token))

        self.assertEqual(response.status_code, 400)

    def test_non_positive_price_is_rejected(self):
        _, token = self.make_user_and_login()

        for price in (0, -50.0):
            with self.subTest(price=price):
                response = self.client.post('/api/v1/places/', json={
                    'title': 'Cozy Apartment', 'price': price,
                    'latitude': 37.7749, 'longitude': -122.4194
                }, headers=self.auth(token))
                self.assertEqual(response.status_code, 400)

    def test_out_of_range_coordinates_are_rejected(self):
        _, token = self.make_user_and_login()
        out_of_range = (('latitude', 91.0), ('latitude', -91.0),
                        ('longitude', 181.0), ('longitude', -181.0))

        for field, value in out_of_range:
            with self.subTest(field=field, value=value):
                payload = {'title': 'Cozy Apartment', 'price': 100.0,
                           'latitude': 37.7749, 'longitude': -122.4194}
                payload[field] = value
                response = self.client.post('/api/v1/places/', json=payload,
                                            headers=self.auth(token))
                self.assertEqual(response.status_code, 400)

    def test_boundary_coordinates_are_accepted(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token, latitude=90.0, longitude=-180.0)
        self.assertIn('id', place)

    def test_a_place_can_be_created_with_amenities(self):
        _, token = self.make_user_and_login()
        wifi = self.make_amenity('Wi-Fi')
        ac = self.make_amenity('Air Conditioning')

        place = self.make_place(token=token,
                                amenities=[wifi['id'], ac['id']])
        detail = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()

        self.assertEqual({a['name'] for a in detail['amenities']},
                         {'Wi-Fi', 'Air Conditioning'})

    def test_unknown_amenity_is_rejected(self):
        _, token = self.make_user_and_login()

        response = self.client.post('/api/v1/places/', json={
            'title': 'Cozy Apartment', 'price': 100.0,
            'latitude': 37.7749, 'longitude': -122.4194,
            'amenities': ['does-not-exist']
        }, headers=self.auth(token))

        self.assertEqual(response.status_code, 400)


class TestPlaceRetrieval(APITestCase):
    """``GET`` on places — public, no token required."""

    def test_anyone_can_list_places(self):
        _, token = self.make_user_and_login()
        self.make_place(token=token)
        self.make_place(token=token, title='Luxury Condo')

        response = self.client.get('/api/v1/places/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(body), 2)
        self.assertEqual({p['title'] for p in body},
                         {'Cozy Apartment', 'Luxury Condo'})

    def test_anyone_can_read_a_place_with_its_relations(self):
        owner, owner_token = self.make_user_and_login(email='own@example.com')
        wifi = self.make_amenity('Wi-Fi')
        place = self.make_place(token=owner_token, amenities=[wifi['id']])
        reviewer, reviewer_token = self.make_user_and_login(
            email='rev@example.com')
        self.make_review(reviewer_token, place['id'])

        response = self.client.get('/api/v1/places/{}'.format(place['id']))
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(body['owner']['id'], owner['id'])
        self.assertEqual(body['owner']['email'], owner['email'])
        self.assertEqual(body['amenities'],
                         [{'id': wifi['id'], 'name': 'Wi-Fi'}])
        self.assertEqual(len(body['reviews']), 1)
        self.assertEqual(body['reviews'][0]['user_id'], reviewer['id'])

    def test_the_owner_block_never_carries_a_password(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token)

        body = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()

        self.assertNotIn('password', body['owner'])

    def test_get_unknown_place(self):
        response = self.client.get('/api/v1/places/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Place not found')


class TestPlaceUpdate(APITestCase):
    """``PUT /api/v1/places/<place_id>`` — the owner, or an administrator."""

    def test_the_owner_can_update_their_place(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token)

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'title': 'Luxury Condo',
                                         'price': 200.0},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Place updated successfully')

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual(updated['title'], 'Luxury Condo')
        self.assertEqual(updated['price'], 200.0)

    def test_a_stranger_cannot_update_a_place(self):
        _, owner_token = self.make_user_and_login(email='own@example.com')
        place = self.make_place(token=owner_token)
        _, other_token = self.make_user_and_login(email='other@example.com')

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'title': 'Hacked'},
                                   headers=self.auth(other_token))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], 'Unauthorized action')

    def test_an_anonymous_caller_cannot_update_a_place(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token)

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'title': 'Hacked'})

        self.assertEqual(response.status_code, 401)

    def test_ownership_cannot_be_transferred_through_the_payload(self):
        owner, token = self.make_user_and_login(email='own@example.com')
        place = self.make_place(token=token)
        other = self.make_user(email='other@example.com')

        self.client.put('/api/v1/places/{}'.format(place['id']),
                        json={'owner_id': other['id']},
                        headers=self.auth(token))

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual(updated['owner']['id'], owner['id'])

    def test_amenities_can_be_replaced(self):
        _, token = self.make_user_and_login()
        wifi = self.make_amenity('Wi-Fi')
        parking = self.make_amenity('Parking')
        place = self.make_place(token=token, amenities=[wifi['id']])

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'amenities': [parking['id']]},
                                   headers=self.auth(token))
        self.assertEqual(response.status_code, 200)

        updated = self.client.get(
            '/api/v1/places/{}'.format(place['id'])).get_json()
        self.assertEqual([a['name'] for a in updated['amenities']],
                         ['Parking'])

    def test_invalid_update_is_rejected(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token)

        response = self.client.put('/api/v1/places/{}'.format(place['id']),
                                   json={'latitude': 200.0},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 400)

    def test_update_of_an_unknown_place(self):
        _, token = self.make_user_and_login()

        response = self.client.put('/api/v1/places/does-not-exist',
                                   json={'title': 'Luxury Condo'},
                                   headers=self.auth(token))

        self.assertEqual(response.status_code, 404)


class TestPlaceReviewsEndpoint(APITestCase):
    """``GET /api/v1/places/<place_id>/reviews`` — public."""

    def test_list_reviews_of_a_place(self):
        _, owner_token = self.make_user_and_login(email='own@example.com')
        place = self.make_place(token=owner_token)
        _, first = self.make_user_and_login(email='first@example.com')
        _, second = self.make_user_and_login(email='second@example.com')
        self.make_review(first, place['id'])
        self.make_review(second, place['id'],
                         text='Very comfortable and clean.', rating=4)

        response = self.client.get(
            '/api/v1/places/{}/reviews'.format(place['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual({r['text'] for r in response.get_json()},
                         {'Great stay!', 'Very comfortable and clean.'})

    def test_a_place_without_reviews_answers_with_an_empty_list(self):
        _, token = self.make_user_and_login()
        place = self.make_place(token=token)

        response = self.client.get(
            '/api/v1/places/{}/reviews'.format(place['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_an_unknown_place_answers_404(self):
        response = self.client.get('/api/v1/places/does-not-exist/reviews')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Place not found')


if __name__ == '__main__':
    unittest.main()
