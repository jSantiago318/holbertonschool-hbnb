"""Place entity of the Business Logic layer."""

from app.models.amenity import Amenity
from app.models.base_model import BaseModel
from app.models.user import User


class Place(BaseModel):
    """A property listed by its owner, reviewable and stocked with amenities.

    A place owns the two collections that carry its relationships: ``reviews``
    (one-to-many with :class:`~app.models.review.Review`) and ``amenities``
    (many-to-many with :class:`~app.models.amenity.Amenity`). Both sides are
    kept in sync by the ``add_*``/``remove_*`` helpers.
    """

    def __init__(self, title, description, price, latitude, longitude, owner):
        super().__init__()
        self.reviews = []
        self.amenities = []
        self.title = title
        self.description = description
        self.price = price
        self.latitude = latitude
        self.longitude = longitude
        self.owner = owner

    # ------------------------------------------------------------------
    # Validated attributes
    # ------------------------------------------------------------------

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        self._title = self.validate_string(value, 'title', max_length=100)

    @property
    def description(self):
        return self._description

    @description.setter
    def description(self, value):
        self._description = self.validate_string(
            value, 'description', required=False)

    @property
    def price(self):
        return self._price

    @price.setter
    def price(self, value):
        price = self.validate_number(value, 'price')
        if price <= 0:
            raise ValueError('price must be a positive value')
        self._price = price

    @property
    def latitude(self):
        return self._latitude

    @latitude.setter
    def latitude(self, value):
        self._latitude = self.validate_number(
            value, 'latitude', minimum=-90.0, maximum=90.0)

    @property
    def longitude(self):
        return self._longitude

    @longitude.setter
    def longitude(self, value):
        self._longitude = self.validate_number(
            value, 'longitude', minimum=-180.0, maximum=180.0)

    @property
    def owner(self):
        return self._owner

    @owner.setter
    def owner(self, value):
        if not isinstance(value, User):
            raise ValueError('owner must be an existing User instance')
        previous = getattr(self, '_owner', None)
        if previous is not None and previous is not value:
            previous.remove_place(self)
        self._owner = value
        value.add_place(self)

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    def add_review(self, review):
        """Attach a review to this place."""
        # Imported here rather than at module level: ``review`` imports
        # ``place``, so a top-level import would close the cycle.
        from app.models.review import Review

        if not isinstance(review, Review):
            raise ValueError('review must be a Review instance')
        if review not in self.reviews:
            self.reviews.append(review)

    def remove_review(self, review):
        """Detach a review from this place."""
        if review in self.reviews:
            self.reviews.remove(review)

    def add_amenity(self, amenity):
        """Record that this place offers ``amenity``."""
        if not isinstance(amenity, Amenity):
            raise ValueError('amenity must be an Amenity instance')
        if amenity not in self.amenities:
            self.amenities.append(amenity)
            amenity.add_place(self)

    def remove_amenity(self, amenity):
        """Record that this place no longer offers ``amenity``."""
        if amenity in self.amenities:
            self.amenities.remove(amenity)
            amenity.remove_place(self)

    def set_amenities(self, amenities):
        """Replace the whole set of amenities offered by this place."""
        for amenity in list(self.amenities):
            self.remove_amenity(amenity)
        for amenity in amenities:
            self.add_amenity(amenity)
