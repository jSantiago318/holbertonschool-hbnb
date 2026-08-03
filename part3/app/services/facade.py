"""Facade linking the Presentation, Business Logic and Persistence layers.

The API layer talks only to ``HBnBFacade``; it never touches repositories or
models directly. That is what made the move from in-memory storage to a
database a change confined to this file's imports.

The facade also translates between the identifiers the API speaks in
(``owner_id``, ``user_id``, ``place_id``, a list of amenity ids) and the entity
instances the models expect, raising ``ValueError`` when an identifier does not
resolve.
"""

from app.models.amenity import Amenity
from app.models.place import Place
from app.models.review import Review
from app.models.user import User
from app.persistence.repository import SQLAlchemyRepository
from app.services.repositories.user_repository import UserRepository


class HBnBFacade:
    """Single entry point for every business operation of the application."""

    def __init__(self):
        self.user_repo = UserRepository()
        self.place_repo = SQLAlchemyRepository(Place)
        self.review_repo = SQLAlchemyRepository(Review)
        self.amenity_repo = SQLAlchemyRepository(Amenity)

    # ------------------------------------------------------------------
    # Users
    # ------------------------------------------------------------------

    def create_user(self, user_data):
        """Create and store a user, hashing the password on the way in.

        Raises:
            ValueError: If an attribute fails validation.
        """
        data = dict(user_data)
        user = User(
            first_name=data.get('first_name'),
            last_name=data.get('last_name'),
            email=data.get('email'),
            password=data.get('password'),
            is_admin=data.get('is_admin', False)
        )
        self.user_repo.add(user)
        return user

    def get_user(self, user_id):
        """Return the user with that id, or ``None``."""
        return self.user_repo.get(user_id)

    def get_user_by_email(self, email):
        """Return the user registered with that email, or ``None``."""
        return self.user_repo.get_user_by_email(email)

    def get_all_users(self):
        """Return every stored user."""
        return self.user_repo.get_all()

    def update_user(self, user_id, user_data):
        """Apply ``user_data`` to a user, or return ``None`` if absent.

        A ``password`` key is re-hashed rather than written through, so the
        column never receives a plaintext value.
        """
        user = self.user_repo.get(user_id)
        if user is None:
            return None

        data = dict(user_data)
        password = data.pop('password', None)
        if password is not None:
            user.hash_password(password)

        self.user_repo.update(user_id, data)
        return user

    # ------------------------------------------------------------------
    # Amenities
    # ------------------------------------------------------------------

    def create_amenity(self, amenity_data):
        """Create and store an amenity."""
        amenity = Amenity(name=dict(amenity_data).get('name'))
        self.amenity_repo.add(amenity)
        return amenity

    def get_amenity(self, amenity_id):
        """Return the amenity with that id, or ``None``."""
        return self.amenity_repo.get(amenity_id)

    def get_amenity_by_name(self, name):
        """Return the amenity registered under that name, or ``None``."""
        if not isinstance(name, str):
            return None
        return self.amenity_repo.get_by_attribute('name', name.strip())

    def get_all_amenities(self):
        """Return every stored amenity."""
        return self.amenity_repo.get_all()

    def update_amenity(self, amenity_id, amenity_data):
        """Apply ``amenity_data`` to an amenity, or ``None`` if absent."""
        if self.amenity_repo.get(amenity_id) is None:
            return None
        self.amenity_repo.update(amenity_id, amenity_data)
        return self.amenity_repo.get(amenity_id)

    # ------------------------------------------------------------------
    # Places
    # ------------------------------------------------------------------

    def create_place(self, place_data):
        """Create and store a place from an API payload.

        ``owner_id`` and ``amenities`` (a list of amenity ids) are resolved to
        the matching entities before the ``Place`` is built.

        Raises:
            ValueError: If an identifier does not resolve or an attribute
                fails validation.
        """
        data = dict(place_data)
        owner = self._require_user(data.pop('owner_id', None), 'owner_id')
        amenities = self._resolve_amenities(data.pop('amenities', None))

        place = Place(
            title=data.get('title'),
            description=data.get('description', ''),
            price=data.get('price'),
            latitude=data.get('latitude'),
            longitude=data.get('longitude'),
            owner=owner
        )
        place.set_amenities(amenities)

        self.place_repo.add(place)
        return place

    def get_place(self, place_id):
        """Return the place with that id, or ``None``.

        The returned object carries its ``owner``, ``amenities`` and
        ``reviews``, which is what the API serialises as extended attributes.
        """
        return self.place_repo.get(place_id)

    def get_all_places(self):
        """Return every stored place."""
        return self.place_repo.get_all()

    def update_place(self, place_id, place_data):
        """Apply ``place_data`` to a place and return it, or ``None``."""
        place = self.place_repo.get(place_id)
        if place is None:
            return None

        data = dict(place_data)
        if 'owner_id' in data:
            data['owner'] = self._require_user(
                data.pop('owner_id'), 'owner_id')
        if 'amenities' in data:
            place.set_amenities(self._resolve_amenities(data.pop('amenities')))

        self.place_repo.update(place_id, data)
        return place

    # ------------------------------------------------------------------
    # Reviews
    # ------------------------------------------------------------------

    def create_review(self, review_data):
        """Create and store a review from an API payload.

        ``user_id`` and ``place_id`` are resolved to the matching entities, so
        a review can never point at a user or a place that does not exist.

        Raises:
            ValueError: If an identifier does not resolve or an attribute
                fails validation.
        """
        data = dict(review_data)
        user = self._require_user(data.pop('user_id', None))
        place = self._require_place(data.pop('place_id', None))

        review = Review(
            text=data.get('text'),
            rating=data.get('rating'),
            place=place,
            user=user
        )
        self.review_repo.add(review)
        return review

    def get_review(self, review_id):
        """Return the review with that id, or ``None``."""
        return self.review_repo.get(review_id)

    def get_all_reviews(self):
        """Return every stored review."""
        return self.review_repo.get_all()

    def get_reviews_by_place(self, place_id):
        """Return the reviews of a place, or ``None`` if the place is absent.

        The empty list and the missing place are distinct results: the API
        answers 200 with ``[]`` for the former and 404 for the latter.
        """
        place = self.place_repo.get(place_id)
        if place is None:
            return None
        return list(place.reviews)

    def get_review_by_user_and_place(self, user_id, place_id):
        """Return the review that user left on that place, or ``None``.

        Used to enforce one review per place per user before the database's
        unique constraint has to.
        """
        place = self.place_repo.get(place_id)
        if place is None:
            return None
        return next(
            (r for r in place.reviews if r.user_id == user_id), None)

    def update_review(self, review_id, review_data):
        """Apply ``review_data`` to a review and return it, or ``None``."""
        if self.review_repo.get(review_id) is None:
            return None

        data = dict(review_data)
        if 'user_id' in data:
            data['user'] = self._require_user(data.pop('user_id'))
        if 'place_id' in data:
            data['place'] = self._require_place(data.pop('place_id'))

        self.review_repo.update(review_id, data)
        return self.review_repo.get(review_id)

    def delete_review(self, review_id):
        """Delete a review.

        Returns:
            ``True`` if a review was deleted, ``False`` if none matched.
        """
        if self.review_repo.get(review_id) is None:
            return False
        self.review_repo.delete(review_id)
        return True

    # ------------------------------------------------------------------
    # Identifier resolution
    # ------------------------------------------------------------------

    def _require_user(self, user_id, field='user_id'):
        """Return the user with that id, or raise ``ValueError``."""
        user = self.user_repo.get(user_id)
        if user is None:
            raise ValueError(
                '{} does not reference an existing user'.format(field))
        return user

    def _require_place(self, place_id, field='place_id'):
        """Return the place with that id, or raise ``ValueError``."""
        place = self.place_repo.get(place_id)
        if place is None:
            raise ValueError(
                '{} does not reference an existing place'.format(field))
        return place

    def _resolve_amenities(self, amenity_ids):
        """Return the amenities matching ``amenity_ids``.

        Raises:
            ValueError: If the argument is not a list of known amenity ids.
        """
        if amenity_ids is None:
            return []
        if not isinstance(amenity_ids, (list, tuple)):
            raise ValueError('amenities must be a list of amenity ids')

        amenities = []
        for amenity_id in amenity_ids:
            amenity = self.amenity_repo.get(amenity_id)
            if amenity is None:
                raise ValueError(
                    'amenities references an unknown amenity: {}'.format(
                        amenity_id))
            amenities.append(amenity)
        return amenities
