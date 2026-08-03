"""User entity of the Business Logic layer."""

import re

from app.models.base_model import BaseModel

#: Deliberately permissive: one ``@``, a dot in the domain, and no whitespace.
EMAIL_PATTERN = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


class User(BaseModel):
    """Someone who can own places and review the places of others.

    A user keeps back-references to the places they own and the reviews they
    wrote, so the one-to-many relationships of the design can be walked from
    either side.
    """

    def __init__(self, first_name, last_name, email, is_admin=False):
        super().__init__()
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.is_admin = is_admin
        self.places = []
        self.reviews = []

    # ------------------------------------------------------------------
    # Validated attributes
    # ------------------------------------------------------------------

    @property
    def first_name(self):
        return self._first_name

    @first_name.setter
    def first_name(self, value):
        self._first_name = self.validate_string(
            value, 'first_name', max_length=50)

    @property
    def last_name(self):
        return self._last_name

    @last_name.setter
    def last_name(self, value):
        self._last_name = self.validate_string(
            value, 'last_name', max_length=50)

    @property
    def email(self):
        return self._email

    @email.setter
    def email(self, value):
        email = self.validate_string(value, 'email')
        if not EMAIL_PATTERN.match(email):
            raise ValueError('email must be a valid email address')
        self._email = email

    @property
    def is_admin(self):
        return self._is_admin

    @is_admin.setter
    def is_admin(self, value):
        if not isinstance(value, bool):
            raise ValueError('is_admin must be a boolean')
        self._is_admin = value

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    def add_place(self, place):
        """Record a place owned by this user."""
        if place not in self.places:
            self.places.append(place)

    def remove_place(self, place):
        """Forget a place this user no longer owns."""
        if place in self.places:
            self.places.remove(place)

    def add_review(self, review):
        """Record a review written by this user."""
        if review not in self.reviews:
            self.reviews.append(review)

    def remove_review(self, review):
        """Forget a review this user no longer wrote."""
        if review in self.reviews:
            self.reviews.remove(review)
