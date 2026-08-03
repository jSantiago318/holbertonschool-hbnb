"""Review entity of the Business Logic layer."""

from app.models.base_model import BaseModel
from app.models.place import Place
from app.models.user import User


class Review(BaseModel):
    """A rating and a comment left by a :class:`User` about a :class:`Place`.

    Assigning ``place`` or ``user`` registers the review on the other side of
    the relationship, so a place always lists the reviews written about it and
    a user always lists the reviews they wrote.
    """

    def __init__(self, text, rating, place, user):
        super().__init__()
        self.text = text
        self.rating = rating
        self.place = place
        self.user = user

    # ------------------------------------------------------------------
    # Validated attributes
    # ------------------------------------------------------------------

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        self._text = self.validate_string(value, 'text')

    @property
    def rating(self):
        return self._rating

    @rating.setter
    def rating(self, value):
        self._rating = self.validate_number(
            value, 'rating', minimum=1, maximum=5, integer=True)

    @property
    def place(self):
        return self._place

    @place.setter
    def place(self, value):
        if not isinstance(value, Place):
            raise ValueError('place must be an existing Place instance')
        previous = getattr(self, '_place', None)
        if previous is not None and previous is not value:
            previous.remove_review(self)
        self._place = value
        value.add_review(self)

    @property
    def user(self):
        return self._user

    @user.setter
    def user(self, value):
        if not isinstance(value, User):
            raise ValueError('user must be an existing User instance')
        previous = getattr(self, '_user', None)
        if previous is not None and previous is not value:
            previous.remove_review(self)
        self._user = value
        value.add_review(self)

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    def delete(self):
        """Detach this review from the place it reviews and from its author."""
        self._place.remove_review(self)
        self._user.remove_review(self)
