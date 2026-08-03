"""Tests for the Business Logic layer, exercised without the API."""

import time
import unittest
import uuid

from app.models.amenity import Amenity
from app.models.base_model import BaseModel
from app.models.place import Place
from app.models.review import Review
from app.models.user import User


def make_user(**overrides):
    """Return a valid user, with the given attributes overridden."""
    attributes = {
        'first_name': 'Alice',
        'last_name': 'Smith',
        'email': 'alice.smith@example.com'
    }
    attributes.update(overrides)
    return User(**attributes)


def make_place(owner=None, **overrides):
    """Return a valid place, with the given attributes overridden."""
    attributes = {
        'title': 'Cozy Apartment',
        'description': 'A nice place to stay',
        'price': 100.0,
        'latitude': 37.7749,
        'longitude': -122.4194,
        'owner': owner or make_user()
    }
    attributes.update(overrides)
    return Place(**attributes)


class TestBaseModel(unittest.TestCase):
    """Identity, timestamps and the generic update mechanism."""

    def test_id_is_a_uuid_string(self):
        user = make_user()
        self.assertIsInstance(user.id, str)
        self.assertEqual(str(uuid.UUID(user.id)), user.id)

    def test_ids_are_unique(self):
        ids = {make_user().id for _ in range(100)}
        self.assertEqual(len(ids), 100)

    def test_timestamps_are_set_on_creation(self):
        user = make_user()
        self.assertIsNotNone(user.created_at)
        self.assertIsNotNone(user.updated_at)

    def test_save_refreshes_updated_at(self):
        user = make_user()
        before = user.updated_at
        time.sleep(0.001)
        user.save()
        self.assertGreater(user.updated_at, before)

    def test_update_applies_values_and_refreshes_updated_at(self):
        user = make_user()
        before = user.updated_at
        time.sleep(0.001)
        user.update({'first_name': 'Bob'})
        self.assertEqual(user.first_name, 'Bob')
        self.assertGreater(user.updated_at, before)

    def test_update_ignores_unknown_keys(self):
        user = make_user()
        user.update({'nickname': 'Al'})
        self.assertFalse(hasattr(user, 'nickname'))

    def test_update_cannot_overwrite_identity_or_created_at(self):
        user = make_user()
        original_id, created_at = user.id, user.created_at
        user.update({'id': 'forged', 'created_at': 'yesterday'})
        self.assertEqual(user.id, original_id)
        self.assertEqual(user.created_at, created_at)

    def test_update_validates_the_new_values(self):
        user = make_user()
        with self.assertRaises(ValueError):
            user.update({'email': 'not-an-email'})
        self.assertEqual(user.email, 'alice.smith@example.com')

    def test_update_rejects_non_dictionaries(self):
        with self.assertRaises(TypeError):
            make_user().update([('first_name', 'Bob')])

    def test_validate_number_rejects_booleans(self):
        with self.assertRaises(ValueError):
            BaseModel.validate_number(True, 'price')


class TestUser(unittest.TestCase):
    """The ``User`` entity."""

    def test_creation(self):
        user = User(first_name='John', last_name='Doe',
                    email='john.doe@example.com')
        self.assertEqual(user.first_name, 'John')
        self.assertEqual(user.last_name, 'Doe')
        self.assertEqual(user.email, 'john.doe@example.com')
        self.assertIs(user.is_admin, False)

    def test_is_admin_can_be_set(self):
        self.assertIs(make_user(is_admin=True).is_admin, True)

    def test_names_are_required(self):
        for field in ('first_name', 'last_name'):
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    make_user(**{field: '   '})

    def test_names_are_capped_at_fifty_characters(self):
        make_user(first_name='a' * 50)
        with self.assertRaises(ValueError):
            make_user(first_name='a' * 51)

    def test_email_is_required(self):
        with self.assertRaises(ValueError):
            make_user(email='')

    def test_email_format_is_checked(self):
        for invalid in ('invalid-email', 'no@domain', 'two@@at.com',
                        'spaced out@example.com', '@example.com'):
            with self.subTest(email=invalid):
                with self.assertRaises(ValueError):
                    make_user(email=invalid)

    def test_is_admin_must_be_a_boolean(self):
        with self.assertRaises(ValueError):
            make_user(is_admin='yes')

    def test_non_string_names_are_rejected(self):
        with self.assertRaises(ValueError):
            make_user(first_name=42)


class TestAmenity(unittest.TestCase):
    """The ``Amenity`` entity."""

    def test_creation(self):
        amenity = Amenity(name='Wi-Fi')
        self.assertEqual(amenity.name, 'Wi-Fi')

    def test_name_is_required(self):
        with self.assertRaises(ValueError):
            Amenity(name='')

    def test_name_is_capped_at_fifty_characters(self):
        with self.assertRaises(ValueError):
            Amenity(name='a' * 51)


class TestPlace(unittest.TestCase):
    """The ``Place`` entity and its relationships."""

    def test_creation(self):
        place = make_place()
        self.assertEqual(place.title, 'Cozy Apartment')
        self.assertEqual(place.price, 100.0)
        self.assertEqual(place.reviews, [])
        self.assertEqual(place.amenities, [])

    def test_title_is_required_and_capped(self):
        with self.assertRaises(ValueError):
            make_place(title='')
        with self.assertRaises(ValueError):
            make_place(title='a' * 101)

    def test_description_is_optional(self):
        self.assertEqual(make_place(description='').description, '')

    def test_price_must_be_positive(self):
        for invalid in (0, -1, -0.01):
            with self.subTest(price=invalid):
                with self.assertRaises(ValueError):
                    make_place(price=invalid)

    def test_price_must_be_a_number(self):
        with self.assertRaises(ValueError):
            make_place(price='100')

    def test_latitude_bounds(self):
        for valid in (-90.0, 0.0, 90.0):
            with self.subTest(latitude=valid):
                self.assertEqual(make_place(latitude=valid).latitude, valid)
        for invalid in (-90.1, 90.1):
            with self.subTest(latitude=invalid):
                with self.assertRaises(ValueError):
                    make_place(latitude=invalid)

    def test_longitude_bounds(self):
        for valid in (-180.0, 0.0, 180.0):
            with self.subTest(longitude=valid):
                self.assertEqual(make_place(longitude=valid).longitude, valid)
        for invalid in (-180.1, 180.1):
            with self.subTest(longitude=invalid):
                with self.assertRaises(ValueError):
                    make_place(longitude=invalid)

    def test_owner_must_be_a_user(self):
        with self.assertRaises(ValueError):
            make_place(owner='not-a-user')

    def test_owner_gains_the_place(self):
        owner = make_user()
        place = make_place(owner=owner)
        self.assertIn(place, owner.places)

    def test_changing_owner_moves_the_place(self):
        first, second = make_user(), make_user(email='bob@example.com')
        place = make_place(owner=first)
        place.owner = second
        self.assertNotIn(place, first.places)
        self.assertIn(place, second.places)

    def test_add_review(self):
        owner = make_user()
        place = make_place(owner=owner)
        review = Review(text='Great stay!', rating=5, place=place, user=owner)
        place.add_review(review)

        self.assertEqual(len(place.reviews), 1)
        self.assertEqual(place.reviews[0].text, 'Great stay!')

    def test_add_review_rejects_other_types(self):
        with self.assertRaises(ValueError):
            make_place().add_review('not-a-review')

    def test_add_amenity_links_both_sides(self):
        place = make_place()
        amenity = Amenity(name='Wi-Fi')
        place.add_amenity(amenity)
        place.add_amenity(amenity)  # adding twice must not duplicate

        self.assertEqual(place.amenities, [amenity])
        self.assertEqual(amenity.places, [place])

    def test_add_amenity_rejects_other_types(self):
        with self.assertRaises(ValueError):
            make_place().add_amenity('Wi-Fi')

    def test_set_amenities_replaces_the_collection(self):
        place = make_place()
        wifi, parking = Amenity(name='Wi-Fi'), Amenity(name='Parking')
        place.add_amenity(wifi)
        place.set_amenities([parking])

        self.assertEqual(place.amenities, [parking])
        self.assertEqual(wifi.places, [])


class TestReview(unittest.TestCase):
    """The ``Review`` entity and its relationships."""

    def test_creation_links_place_and_author(self):
        author = make_user()
        place = make_place()
        review = Review(text='Great stay!', rating=5, place=place, user=author)

        self.assertEqual(review.text, 'Great stay!')
        self.assertEqual(review.rating, 5)
        self.assertIn(review, place.reviews)
        self.assertIn(review, author.reviews)

    def test_text_is_required(self):
        with self.assertRaises(ValueError):
            Review(text='  ', rating=5, place=make_place(), user=make_user())

    def test_rating_bounds(self):
        place, user = make_place(), make_user()
        for valid in (1, 5):
            with self.subTest(rating=valid):
                self.assertEqual(
                    Review(text='ok', rating=valid, place=place,
                           user=user).rating, valid)
        for invalid in (0, 6, -1):
            with self.subTest(rating=invalid):
                with self.assertRaises(ValueError):
                    Review(text='ok', rating=invalid, place=place, user=user)

    def test_rating_must_be_a_whole_number(self):
        with self.assertRaises(ValueError):
            Review(text='ok', rating=4.5, place=make_place(),
                   user=make_user())

    def test_place_and_user_must_be_entities(self):
        with self.assertRaises(ValueError):
            Review(text='ok', rating=5, place='nope', user=make_user())
        with self.assertRaises(ValueError):
            Review(text='ok', rating=5, place=make_place(), user='nope')

    def test_delete_detaches_from_place_and_author(self):
        author, place = make_user(), make_place()
        review = Review(text='ok', rating=5, place=place, user=author)
        review.delete()

        self.assertNotIn(review, place.reviews)
        self.assertNotIn(review, author.reviews)


if __name__ == '__main__':
    unittest.main()
