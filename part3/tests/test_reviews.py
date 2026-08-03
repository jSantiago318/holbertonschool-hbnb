"""Tests for ``/api/v1/reviews``."""

import unittest

from tests.base import APITestCase


class ReviewTestCase(APITestCase):
    """Sets up an owner with a place and a separate reviewer."""

    def setUp(self):
        super().setUp()
        self.owner, self.owner_token = self.make_user_and_login(
            email='owner@example.com')
        self.place = self.make_place(token=self.owner_token)
        self.reviewer, self.reviewer_token = self.make_user_and_login(
            email='reviewer@example.com')


class TestReviewCreation(ReviewTestCase):
    """``POST /api/v1/reviews/`` and the two rules that guard it."""

    def test_an_authenticated_user_can_review_a_place(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!', 'rating': 5,
            'place_id': self.place['id']
        }, headers=self.auth(self.reviewer_token))
        body = response.get_json()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(body['text'], 'Great place to stay!')
        self.assertEqual(body['rating'], 5)
        self.assertEqual(body['user_id'], self.reviewer['id'])
        self.assertEqual(body['place_id'], self.place['id'])

    def test_the_author_is_taken_from_the_token_not_the_payload(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!', 'rating': 5,
            'place_id': self.place['id'],
            'user_id': self.owner['id']          # must be ignored
        }, headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()['user_id'], self.reviewer['id'])

    def test_an_anonymous_caller_cannot_review(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!', 'rating': 5,
            'place_id': self.place['id']})

        self.assertEqual(response.status_code, 401)

    def test_nobody_reviews_their_own_place(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': 'My own place is wonderful', 'rating': 5,
            'place_id': self.place['id']
        }, headers=self.auth(self.owner_token))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'You cannot review your own place')

    def test_nobody_reviews_the_same_place_twice(self):
        self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Actually, on reflection...', 'rating': 3,
            'place_id': self.place['id']
        }, headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()['error'],
                         'You have already reviewed this place')

    def test_two_different_users_may_review_the_same_place(self):
        self.make_review(self.reviewer_token, self.place['id'])
        _, other_token = self.make_user_and_login(email='other@example.com')

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'I liked it too', 'rating': 4,
            'place_id': self.place['id']
        }, headers=self.auth(other_token))

        self.assertEqual(response.status_code, 201)

    def test_unknown_place_is_rejected(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Great place to stay!', 'rating': 5,
            'place_id': 'does-not-exist'
        }, headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 400)

    def test_missing_fields_are_rejected(self):
        response = self.client.post(
            '/api/v1/reviews/', json={'text': 'Great place to stay!'},
            headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 400)

    def test_empty_text_is_rejected(self):
        response = self.client.post('/api/v1/reviews/', json={
            'text': '   ', 'rating': 5, 'place_id': self.place['id']
        }, headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 400)

    def test_out_of_range_rating_is_rejected(self):
        for rating in (0, 6, -1):
            with self.subTest(rating=rating):
                response = self.client.post('/api/v1/reviews/', json={
                    'text': 'Great place to stay!', 'rating': rating,
                    'place_id': self.place['id']
                }, headers=self.auth(self.reviewer_token))
                self.assertEqual(response.status_code, 400)


class TestReviewRetrieval(ReviewTestCase):
    """``GET`` on reviews — public."""

    def test_list_reviews(self):
        self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.get('/api/v1/reviews/')
        body = response.get_json()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(body), 1)
        self.assertEqual(set(body[0]), {'id', 'text', 'rating'})

    def test_list_reviews_when_empty(self):
        response = self.client.get('/api/v1/reviews/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def test_get_review_by_id(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.get('/api/v1/reviews/{}'.format(review['id']))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), review)

    def test_get_unknown_review(self):
        response = self.client.get('/api/v1/reviews/does-not-exist')

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Review not found')


class TestReviewUpdate(ReviewTestCase):
    """``PUT /api/v1/reviews/<review_id>`` — the author, or an admin."""

    def test_the_author_can_update_their_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'text': 'Amazing stay!',
                                         'rating': 4},
                                   headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Review updated successfully')

        updated = self.client.get(
            '/api/v1/reviews/{}'.format(review['id'])).get_json()
        self.assertEqual(updated['text'], 'Amazing stay!')
        self.assertEqual(updated['rating'], 4)

    def test_a_stranger_cannot_update_a_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])
        _, other_token = self.make_user_and_login(email='other@example.com')

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'text': 'Hacked'},
                                   headers=self.auth(other_token))

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.get_json()['error'], 'Unauthorized action')

    def test_the_place_owner_cannot_edit_a_review_of_their_place(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'text': 'Actually it was perfect'},
                                   headers=self.auth(self.owner_token))

        self.assertEqual(response.status_code, 403)

    def test_an_anonymous_caller_cannot_update_a_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'text': 'Hacked'})

        self.assertEqual(response.status_code, 401)

    def test_invalid_rating_is_rejected(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.put('/api/v1/reviews/{}'.format(review['id']),
                                   json={'rating': 10},
                                   headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 400)

    def test_a_review_cannot_be_moved_to_another_place(self):
        review = self.make_review(self.reviewer_token, self.place['id'])
        other_place = self.make_place(token=self.owner_token,
                                      title='Another Place')

        self.client.put('/api/v1/reviews/{}'.format(review['id']),
                        json={'place_id': other_place['id']},
                        headers=self.auth(self.reviewer_token))

        updated = self.client.get(
            '/api/v1/reviews/{}'.format(review['id'])).get_json()
        self.assertEqual(updated['place_id'], self.place['id'])

    def test_update_of_an_unknown_review(self):
        response = self.client.put('/api/v1/reviews/does-not-exist',
                                   json={'text': 'Amazing stay!'},
                                   headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 404)


class TestReviewDeletion(ReviewTestCase):
    """``DELETE /api/v1/reviews/<review_id>`` — the author, or an admin."""

    def test_the_author_can_delete_their_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.delete(
            '/api/v1/reviews/{}'.format(review['id']),
            headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['message'],
                         'Review deleted successfully')
        self.assertEqual(
            self.client.get(
                '/api/v1/reviews/{}'.format(review['id'])).status_code, 404)

    def test_deleting_detaches_the_review_from_its_place(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        self.client.delete('/api/v1/reviews/{}'.format(review['id']),
                           headers=self.auth(self.reviewer_token))

        remaining = self.client.get(
            '/api/v1/places/{}/reviews'.format(self.place['id'])).get_json()
        self.assertEqual(remaining, [])

    def test_a_stranger_cannot_delete_a_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])
        _, other_token = self.make_user_and_login(email='other@example.com')

        response = self.client.delete(
            '/api/v1/reviews/{}'.format(review['id']),
            headers=self.auth(other_token))

        self.assertEqual(response.status_code, 403)

    def test_an_anonymous_caller_cannot_delete_a_review(self):
        review = self.make_review(self.reviewer_token, self.place['id'])

        response = self.client.delete(
            '/api/v1/reviews/{}'.format(review['id']))

        self.assertEqual(response.status_code, 401)

    def test_delete_of_an_unknown_review(self):
        response = self.client.delete('/api/v1/reviews/does-not-exist',
                                      headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()['error'], 'Review not found')

    def test_deleting_a_review_frees_the_one_review_rule(self):
        review = self.make_review(self.reviewer_token, self.place['id'])
        self.client.delete('/api/v1/reviews/{}'.format(review['id']),
                           headers=self.auth(self.reviewer_token))

        response = self.client.post('/api/v1/reviews/', json={
            'text': 'Second thoughts', 'rating': 3,
            'place_id': self.place['id']
        }, headers=self.auth(self.reviewer_token))

        self.assertEqual(response.status_code, 201)


if __name__ == '__main__':
    unittest.main()
