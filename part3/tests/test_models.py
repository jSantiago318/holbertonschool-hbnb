"""Tests for the Business Logic layer, exercised without the API."""

import itertools
import time
import unittest
import uuid

from app import db
from app.models.amenity import Amenity
from app.models.base_model import BaseModel
from app.models.place import Place
from app.models.review import Review
from app.models.user import User
from tests.base import ModelTestCase


#: Emails are unique in the database, and a test that builds several users
#: would otherwise trip that constraint the moment the session flushes.
_EMAILS = itertools.count()


def make_user(**overrides):
    """Return a valid user, with the given attributes overridden."""
    attributes = {
        'first_name': 'Alice',
        'last_name': 'Smith',
        'email': 'alice.smith+{}@example.com'.format(next(_EMAILS)),
        'password': 'password123'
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
        'owner': owner if owner is not None else make_user()
    }
    attributes.update(overrides)
    return Place(**attributes)


class TestBaseModel(ModelTestCase):
    """Identity, timestamps and the generic update mechanism."""

    def test_id_is_a_uuid_string(self):
        user = make_user()
        self.assertIsInstance(user.id, str)
        self.assertEqual(str(uuid.UUID(user.id)), user.id)

    def test_ids_are_unique(self):
        ids = {make_user().id for _ in range(50)}
        self.assertEqual(len(ids), 50)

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
        original = user.email
        with self.assertRaises(ValueError):
            user.update({'email': 'not-an-email'})
        self.assertEqual(user.email, original)

    def test_update_rejects_non_dictionaries(self):
        with self.assertRaises(TypeError):
            make_user().update([('first_name', 'Bob')])

    def test_validate_number_rejects_booleans(self):
        with self.assertRaises(ValueError):
            BaseModel.validate_number(True, 'price')


class TestUser(ModelTestCase):
    """The ``User`` entity."""

    def test_creation(self):
        user = User(first_name='John', last_name='Doe',
                    email='john.doe@example.com', password='password123')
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

    def test_email_format_is_checked(self):
        for invalid in ('invalid-email', 'no@domain', 'two@@at.com',
                        'spaced out@example.com', '@example.com', ''):
            with self.subTest(email=invalid):
                with self.assertRaises(ValueError):
                    make_user(email=invalid)

    def test_is_admin_must_be_a_boolean(self):
        with self.assertRaises(ValueError):
            make_user(is_admin='yes')

    # --- passwords ----------------------------------------------------

    def test_password_is_stored_hashed(self):
        user = make_user(password='password123')
        self.assertNotEqual(user.password, 'password123')
        self.assertTrue(user.password.startswith('$2b$'))

    def test_verify_password(self):
        user = make_user(password='password123')
        self.assertTrue(user.verify_password('password123'))
        self.assertFalse(user.verify_password('wrong-password'))

    def test_verify_password_rejects_non_strings(self):
        self.assertFalse(make_user().verify_password(None))

    def test_two_users_with_the_same_password_get_different_hashes(self):
        first = make_user(password='password123')
        second = make_user(email='b@example.com', password='password123')
        self.assertNotEqual(first.password, second.password)

    def test_password_is_required(self):
        for invalid in ('', None, 12345):
            with self.subTest(password=invalid):
                with self.assertRaises(ValueError):
                    make_user(password=invalid)

    def test_update_cannot_write_a_plaintext_password(self):
        user = make_user()
        digest = user.password
        user.update({'password': 'plaintext!'})
        self.assertEqual(user.password, digest)
        self.assertFalse(user.verify_password('plaintext!'))

    def test_hash_password_keeps_surrounding_whitespace(self):
        user = make_user(password='  spaced  ')
        self.assertTrue(user.verify_password('  spaced  '))
        self.assertFalse(user.verify_password('spaced'))


class TestAmenity(ModelTestCase):
    """The ``Amenity`` entity."""

    def test_creation(self):
        self.assertEqual(Amenity(name='Wi-Fi').name, 'Wi-Fi')

    def test_name_is_required(self):
        with self.assertRaises(ValueError):
            Amenity(name='')

    def test_name_is_capped_at_fifty_characters(self):
        with self.assertRaises(ValueError):
            Amenity(name='a' * 51)

    def test_name_is_unique_in_the_database(self):
        db.session.add(Amenity(name='Wi-Fi'))
        db.session.commit()
        db.session.add(Amenity(name='Wi-Fi'))
        with self.assertRaises(Exception):
            db.session.commit()
        db.session.rollback()


class TestPlace(ModelTestCase):
    """The ``Place`` entity and its relationships."""

    def test_creation(self):
        place = make_place()
        self.assertEqual(place.title, 'Cozy Apartment')
        self.assertEqual(place.price, 100.0)
        self.assertEqual(list(place.reviews), [])
        self.assertEqual(list(place.amenities), [])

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

    def test_add_amenity_links_both_sides(self):
        place = make_place()
        amenity = Amenity(name='Wi-Fi')
        place.add_amenity(amenity)
        place.add_amenity(amenity)  # adding twice must not duplicate

        self.assertEqual(list(place.amenities), [amenity])
        self.assertEqual(list(amenity.places), [place])

    def test_add_amenity_rejects_other_types(self):
        with self.assertRaises(ValueError):
            make_place().add_amenity('Wi-Fi')

    def test_set_amenities_replaces_the_collection(self):
        place = make_place()
        wifi, parking = Amenity(name='Wi-Fi'), Amenity(name='Parking')
        place.add_amenity(wifi)
        place.set_amenities([parking])

        self.assertEqual(list(place.amenities), [parking])
        self.assertEqual(list(wifi.places), [])

    def test_foreign_key_is_written_on_commit(self):
        owner = make_user()
        place = make_place(owner=owner)
        db.session.add_all([owner, place])
        db.session.commit()
        self.assertEqual(place.owner_id, owner.id)


class TestReview(ModelTestCase):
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
        place, user = make_place(), make_user(email='r@example.com')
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

    def test_place_must_be_an_entity(self):
        with self.assertRaises(ValueError):
            Review(text='ok', rating=5, place='nope', user=make_user())

    def test_user_must_be_an_entity(self):
        with self.assertRaises(ValueError):
            Review(text='ok', rating=5, place=make_place(), user='nope')

    def test_foreign_keys_are_written_on_commit(self):
        author = make_user()
        place = make_place()
        review = Review(text='ok', rating=5, place=place, user=author)
        db.session.add_all([author, place, review])
        db.session.commit()

        self.assertEqual(review.user_id, author.id)
        self.assertEqual(review.place_id, place.id)

    def test_a_user_can_review_a_place_only_once(self):
        author = make_user(email='author@example.com')
        place = make_place()
        db.session.add_all([author, place])
        db.session.add(Review(text='first', rating=5, place=place,
                              user=author))
        db.session.commit()

        db.session.add(Review(text='second', rating=4, place=place,
                              user=author))
        with self.assertRaises(Exception):
            db.session.commit()
        db.session.rollback()


if __name__ == '__main__':
    unittest.main()
