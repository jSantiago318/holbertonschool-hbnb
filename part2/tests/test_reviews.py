"""Tests for ``/api/v1/reviews``."""

import unittest

from tests.base import APITestCase


class TestReviewEndpoints(APITestCase):
    """POST, GET, PUT and DELETE on the reviews resource."""

    def test_create_review(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!',
            'rating': 5,
            'user_id': reviewer['id'],
            'place_id': place['id']
        })
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['text'], 'Great place to stay!')
        self.assertEqual(body['rating'], 5)
        self.assertEqual(body['user_id'], reviewer['id'])
        self.assertEqual(body['place_id'], place['id'])
        self.assertIn('id', body)

    def test_create_review_unknown_user(self):
        place = self.make_place()

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!',
            'rating': 5,
            'user_id': 'does-not-exist',
            'place_id': place['id']
        })
        self.assertEqual(response.status_code, 400)

    def test_create_review_unknown_place(self):
        reviewer = self.make_user()

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!',
            'rating': 5,
            'user_id': reviewer['id'],
            'place_id': 'does-not-exist'
        })
        self.assertEqual(response.status_code, 400)

    def test_create_review_missing_fields(self):
        response = self.client.post('/api/v1/reviews/',
                                    json={'text': 'Great place to stay!'})
        self.assertEqual(response.status_code, 400)

    def test_create_review_empty_text(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')

        response = self.client.post('/api/v1/reviews/', json={
            'text': '   ',
            'rating': 5,
            'user_id': reviewer['id'],
            'place_id': place['id']
        })
        self.assertEqual(response.status_code, 400)

    def test_create_review_rejects_out_of_range_rating(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')

        for rating in (0, 6, -1):
            with self.subTest(rating=rating):
                response = self.client.post('/api/v1/reviews/', json={
                    'text': 'Great place to stay!',
                    'rating': rating,
                    'user_id': reviewer['id'],
                    'place_id': place['id']
                })
                self.assertEqual(response.status_code, 400)

    def test_list_reviews(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')
        self.make_review(place_id=place['id'], user_id=reviewer['id'])
        self.make_review(place_id=place['id'], user_id=reviewer['id'],
                         text='Very comfortable and clean.', rating=4)

        response = self.client.get('/api/v1/reviews/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(body), 2)
        self.assertEqual(set(body[0]), {'id', 'text', 'rating'})

    def test_list_reviews_when_empty(self):
        response = self.client.get('/api/v1/reviews/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_get_review_by_id(self):
        review = self.make_review()

        response = self.client.get('/api/v1/reviews/{}'.format(review['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), review)

    def test_get_unknown_review(self):
        response = self.client.get('/api/v1/reviews/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Review not found')

    def test_update_review(self):
        review = self.make_review()

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'text': 'Amazing stay!',
                                         'rating': 4})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Review updated successfully')

        updated = self.client.get(
            '/api/v1/reviews/{}'.format(review['id'])).get_json()
        self.assertEqual(updated['text'], 'Amazing stay!')
        self.assertEqual(updated['rating'], 4)

    def test_update_review_invalid_rating(self):
        review = self.make_review()

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'rating': 10})

        self.assertEqual(response.status_code, 400)

    def test_update_unknown_review(self):
        response = self.client.put('/api/v1/reviews/does-not-exist',
                                   json={'text': 'Amazing stay!'})

        self.assertEqual(response.status_code, 404)

    def test_delete_review(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')
        review = self.make_review(place_id=place['id'],
                                  user_id=reviewer['id'])

        response = self.client.delete(
            '/api/v1/reviews/{}'.format(review['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Review deleted successfully')
        self.assertEqual(
            self.client.get(
                '/api/v1/reviews/{}'.format(review['id'])).status_code, 404)

    def test_delete_review_detaches_it_from_its_place(self):
        place = self.make_place()
        reviewer = self.make_user(email='reviewer@example.com')
        review = self.make_review(place_id=place['id'],
                                  user_id=reviewer['id'])

        self.client.delete('/api/v1/reviews/{}'.format(review['id']))

        remaining = self.client.get(
            '/api/v1/places/{}/reviews'.format(place['id'])).get_json()
        self.assertEqual(remaining, [])

    def test_delete_unknown_review(self):
        response = self.client.delete('/api/v1/reviews/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Review not found')


if __name__ == '__main__':
    unittest.main()
