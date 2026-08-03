"""Amenity entity of the Business Logic layer."""

from app.models.base_model import BaseModel


class Amenity(BaseModel):
    """A feature a place can offer, such as "Wi-Fi" or "Parking".

    The ``places`` list is the other half of the many-to-many relationship
    maintained by :meth:`app.models.place.Place.add_amenity`.
    """

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.places = []

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = self.validate_string(value, 'name', max_length=50)

    def add_place(self, place):
        """Record a place offering this amenity."""
        if place not in self.places:
            self.places.append(place)

    def remove_place(self, place):
        """Forget a place that no longer offers this amenity."""
        if place in self.places:
            self.places.remove(place)
