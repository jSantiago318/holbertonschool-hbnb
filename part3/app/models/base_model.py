"""Common behaviour shared by every entity of the Business Logic layer.

``BaseModel`` is an abstract SQLAlchemy model: it contributes the identity and
audit columns to every table without owning one itself, and carries the
validation helpers the concrete entities reuse in their ``@validates`` hooks.
"""

import uuid
from datetime import datetime

from app import db


class BaseModel(db.Model):
    """Base class for ``User``, ``Place``, ``Review`` and ``Amenity``.

    Concrete entities validate through SQLAlchemy's ``@validates`` hooks rather
    than in their constructors, so a rule is enforced identically whether the
    value arrives at creation time or through :meth:`update`.
    """

    #: No table of its own; the columns below are copied into each subclass.
    __abstract__ = True

    id = db.Column(
        db.String(36), primary_key=True,
        default=lambda: str(uuid.uuid4()))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    #: Attributes :meth:`update` must never overwrite.
    _PROTECTED = ('id', 'created_at', 'updated_at')

    def __init__(self):
        super().__init__()
        # Assigned eagerly rather than left to the column defaults, which only
        # fire at flush time: callers read ``obj.id`` before the commit.
        self.id = str(uuid.uuid4())
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def save(self):
        """Refresh ``updated_at`` to mark the object as modified."""
        self.updated_at = datetime.utcnow()

    def update(self, data):
        """Apply the attributes of ``data`` to the object.

        Unknown keys and the protected identity/timestamp attributes are
        ignored; every applied value goes through the ``@validates`` hooks, so
        the usual validation rules still apply. Persisting the change is the
        repository's job.

        Args:
            data: Mapping of attribute names to their new values.

        Raises:
            TypeError: If ``data`` is not a dictionary.
            ValueError: If one of the new values fails validation.
        """
        if not isinstance(data, dict):
            raise TypeError('update() expects a dictionary of attributes')

        for key, value in data.items():
            if key in self._PROTECTED:
                continue
            if hasattr(self, key):
                setattr(self, key, value)

        self.save()

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------

    @staticmethod
    def validate_string(value, field, max_length=None, required=True):
        """Return ``value`` stripped of surrounding whitespace.

        Args:
            value: The raw value to check.
            field: Attribute name, used to build the error message.
            max_length: Maximum number of characters allowed, if any.
            required: When true, an empty string is rejected.

        Returns:
            The validated string.

        Raises:
            ValueError: If the value is not a valid string for that field.
        """
        if value is None:
            value = ''
        if not isinstance(value, str):
            raise ValueError('{} must be a string'.format(field))

        value = value.strip()
        if required and not value:
            raise ValueError('{} is required'.format(field))
        if max_length is not None and len(value) > max_length:
            raise ValueError(
                '{} must not exceed {} characters'.format(field, max_length)
            )
        return value

    @staticmethod
    def validate_number(value, field, minimum=None, maximum=None,
                        integer=False):
        """Return ``value`` as a number lying within the given bounds.

        Args:
            value: The raw value to check.
            field: Attribute name, used to build the error message.
            minimum: Inclusive lower bound, if any.
            maximum: Inclusive upper bound, if any.
            integer: When true, the value must be a whole number.

        Returns:
            The validated number, as an ``int`` when ``integer`` is true and a
            ``float`` otherwise.

        Raises:
            ValueError: If the value is not a number or is out of bounds.
        """
        # ``bool`` subclasses ``int``; True must not pass as the number 1.
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError('{} must be a number'.format(field))

        if integer:
            if value != int(value):
                raise ValueError('{} must be an integer'.format(field))
            value = int(value)
        else:
            value = float(value)

        if minimum is not None and maximum is not None:
            if not minimum <= value <= maximum:
                raise ValueError('{} must be between {} and {}'.format(
                    field, minimum, maximum))
        elif minimum is not None and value < minimum:
            raise ValueError(
                '{} must be greater than or equal to {}'.format(field, minimum)
            )
        elif maximum is not None and value > maximum:
            raise ValueError(
                '{} must be less than or equal to {}'.format(field, maximum)
            )
        return value
