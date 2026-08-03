"""Review entity, mapped to the ``reviews`` table."""

from sqlalchemy.orm import validates

from app import db
from app.models.base_model import BaseModel


class Review(BaseModel):
    """A rating and a comment left by a user about a place.

    ``place`` and ``user`` arrive as the backrefs of ``Place.reviews`` and
    ``User.reviews``. The unique constraint below is the database-level half of
    the "one review per place per user" rule the API also enforces.
    """

    __tablename__ = 'reviews'

    text = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    user_id = db.Column(
        db.String(36), db.ForeignKey('users.id'), nullable=False)
    place_id = db.Column(
        db.String(36), db.ForeignKey('places.id'), nullable=False)

    __table_args__ = (
        db.UniqueConstraint('user_id', 'place_id', name='unique_user_place'),
    )

    def __init__(self, text, rating, place, user):
        super().__init__()
        self.text = text
        self.rating = rating
        self.place = place
        self.user = user

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @validates('text')
    def validate_text(self, key, value):
        """The review body is required."""
        return self.validate_string(value, key)

    @validates('rating')
    def validate_rating(self, key, value):
        """The rating is a whole number between 1 and 5."""
        return self.validate_number(
            value, key, minimum=1, maximum=5, integer=True)

    @validates('place')
    def validate_place(self, key, value):
        """A review always concerns an existing place."""
        from app.models.place import Place

        if not isinstance(value, Place):
            raise ValueError('place must be an existing Place instance')
        return value

    @validates('user')
    def validate_user(self, key, value):
        """A review always has an existing author."""
        from app.models.user import User

        if not isinstance(value, User):
            raise ValueError('user must be an existing User instance')
        return value
