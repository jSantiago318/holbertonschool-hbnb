"""Amenity entity, mapped to the ``amenities`` table."""

from sqlalchemy.orm import validates

from app import db
from app.models.base_model import BaseModel


class Amenity(BaseModel):
    """A feature a place can offer, such as "Wi-Fi" or "Parking".

    ``places`` is the other half of the many-to-many relationship declared on
    :class:`~app.models.place.Place`.
    """

    __tablename__ = 'amenities'

    name = db.Column(db.String(50), nullable=False, unique=True)

    def __init__(self, name):
        super().__init__()
        self.name = name

    @validates('name')
    def validate_name(self, key, value):
        """The name is required and capped at 50 characters."""
        return self.validate_string(value, key, max_length=50)
