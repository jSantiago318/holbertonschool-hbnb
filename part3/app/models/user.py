"""User entity, mapped to the ``users`` table."""

import re

from sqlalchemy.orm import validates

from app import bcrypt, db
from app.models.base_model import BaseModel

#: Deliberately permissive: one ``@``, a dot in the domain, and no whitespace.
EMAIL_PATTERN = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


class User(BaseModel):
    """Someone who can own places and review the places of others.

    The stored ``password`` is always a bcrypt digest. :meth:`hash_password` is
    the only way in, and ``password`` is protected against :meth:`update` so a
    plaintext value can never reach the column by accident.
    """

    __tablename__ = 'users'

    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)

    places = db.relationship(
        'Place', backref='owner', lazy=True,
        cascade='all, delete-orphan')
    reviews = db.relationship(
        'Review', backref='user', lazy=True,
        cascade='all, delete-orphan')

    _PROTECTED = BaseModel._PROTECTED + ('password',)

    def __init__(self, first_name, last_name, email, password,
                 is_admin=False):
        super().__init__()
        self.first_name = first_name
        self.last_name = last_name
        self.email = email
        self.is_admin = is_admin
        self.hash_password(password)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    @validates('first_name', 'last_name')
    def validate_name(self, key, value):
        """Names are required and capped at 50 characters."""
        return self.validate_string(value, key, max_length=50)

    @validates('email')
    def validate_email(self, key, value):
        """The email is required and must look like an address."""
        email = self.validate_string(value, key, max_length=120)
        if not EMAIL_PATTERN.match(email):
            raise ValueError('email must be a valid email address')
        return email

    @validates('is_admin')
    def validate_is_admin(self, key, value):
        """The admin flag is a boolean, never a truthy stand-in."""
        if not isinstance(value, bool):
            raise ValueError('is_admin must be a boolean')
        return value

    # ------------------------------------------------------------------
    # Passwords
    # ------------------------------------------------------------------

    def hash_password(self, password):
        """Hash ``password`` with bcrypt and store the digest.

        Raises:
            ValueError: If the password is missing or not a string.
        """
        # Not run through validate_string: leading and trailing spaces are
        # legitimate password characters and must not be stripped away.
        if not isinstance(password, str) or not password:
            raise ValueError('password is required')
        self.password = bcrypt.generate_password_hash(password).decode('utf-8')

    def verify_password(self, password):
        """Return ``True`` when ``password`` matches the stored digest."""
        if not self.password or not isinstance(password, str):
            return False
        return bcrypt.check_password_hash(self.password, password)
