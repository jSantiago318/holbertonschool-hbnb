"""Place entity, mapped to the ``places`` table."""

from sqlalchemy.orm import validates

from app import db
from app.models.amenity import Amenity
from app.models.base_model import BaseModel

#: Association table carrying the many-to-many link between places and
#: amenities. Its composite primary key stops a pair being recorded twice.
place_amenity = db.Table(
    'place_amenity',
    db.Column('place_id', db.String(36), db.ForeignKey('places.id'),
              primary_key=True),
    db.Column('amenity_id', db.String(36), db.ForeignKey('amenities.id'),
              primary_key=True)
)


class Place(BaseModel):
    """A property listed by its owner, reviewable and stocked with amenities.

    ``owner`` arrives as the backref of ``User.places``; ``reviews`` and
    ``amenities`` are declared here. SQLAlchemy keeps every one of them
    consistent from both sides.
    """

    __tablename__ = 'places'

    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default='')
    price = db.Column(db.Float, nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    owner_id = db.Column(
        db.String(36), db.ForeignKey('users.id'), nullable=False)

    reviews = db.relationship(
        'Review', backref='place', lazy=True,
        cascade='all, delete-orphan')
    amenities = db.relationship(
        'Amenity', secondary=place_amenity, lazy='subquery',
        backref=db.backref('places', lazy=True))

    def __init__(self, title, description, price, latitude, longitude, owner):
        super().__init__()
        self.title = title
        self.description = description
        self.price = price
        self.latitude = latitude
        self.longitude = longitude
        self.owner = owner

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @validates('title')
    def validate_title(self, key, value):
        """The title is required and capped at 100 characters."""
        return self.validate_string(value, key, max_length=100)

    @validates('description')
    def validate_description(self, key, value):
        """The description is optional and stored stripped."""
        return self.validate_string(value, key, required=False)

    @validates('price')
    def validate_price(self, key, value):
        """The price per night must be a positive number."""
        price = self.validate_number(value, key)
        if price <= 0:
            raise ValueError('price must be a positive value')
        return price

    @validates('latitude')
    def validate_latitude(self, key, value):
        """Latitude lies between -90 and 90 degrees."""
        return self.validate_number(value, key, minimum=-90.0, maximum=90.0)

    @validates('longitude')
    def validate_longitude(self, key, value):
        """Longitude lies between -180 and 180 degrees."""
        return self.validate_number(value, key, minimum=-180.0, maximum=180.0)

    @validates('owner')
    def validate_owner(self, key, value):
        """A place is always owned by an existing user."""
        # Imported here rather than at module level: ``user`` is imported by
        # this module's siblings and a top-level import would close a cycle.
        from app.models.user import User

        if not isinstance(value, User):
            raise ValueError('owner must be an existing User instance')
        return value

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    def add_amenity(self, amenity):
        """Record that this place offers ``amenity``."""
        if not isinstance(amenity, Amenity):
            raise ValueError('amenity must be an Amenity instance')
        if amenity not in self.amenities:
            self.amenities.append(amenity)

    def remove_amenity(self, amenity):
        """Record that this place no longer offers ``amenity``."""
        if amenity in self.amenities:
            self.amenities.remove(amenity)

    def set_amenities(self, amenities):
        """Replace the whole set of amenities offered by this place."""
        for amenity in list(self.amenities):
            self.remove_amenity(amenity)
        for amenity in amenities:
            self.add_amenity(amenity)
