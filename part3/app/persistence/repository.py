"""Persistence layer: repository interface and its implementations.

The abstract ``Repository`` defines the storage contract used by the Business
Logic layer. ``InMemoryRepository`` was the Part 2 implementation and is kept
because it still documents the contract in its simplest form;
``SQLAlchemyRepository`` is the one the application now runs on.

Because both honour the same interface, swapping storage is a one-line change
in the facade — nothing else in the application knows the difference.
"""

from abc import ABC, abstractmethod

from sqlalchemy.exc import IntegrityError

from app import db


class Repository(ABC):
    """Storage contract every repository implementation must honour."""

    @abstractmethod
    def add(self, obj):
        pass

    @abstractmethod
    def get(self, obj_id):
        pass

    @abstractmethod
    def get_all(self):
        pass

    @abstractmethod
    def update(self, obj_id, data):
        pass

    @abstractmethod
    def delete(self, obj_id):
        pass

    @abstractmethod
    def get_by_attribute(self, attr_name, attr_value):
        pass


class InMemoryRepository(Repository):
    """Repository keeping objects in a dictionary keyed by object id."""

    def __init__(self):
        self._storage = {}

    def add(self, obj):
        self._storage[obj.id] = obj

    def get(self, obj_id):
        return self._storage.get(obj_id)

    def get_all(self):
        return list(self._storage.values())

    def update(self, obj_id, data):
        obj = self.get(obj_id)
        if obj:
            obj.update(data)

    def delete(self, obj_id):
        if obj_id in self._storage:
            del self._storage[obj_id]

    def get_by_attribute(self, attr_name, attr_value):
        return next(
            (obj for obj in self._storage.values()
             if getattr(obj, attr_name) == attr_value),
            None
        )


class SQLAlchemyRepository(Repository):
    """Repository backed by a database, through the SQLAlchemy ORM.

    One instance serves one mapped model, so the facade holds a repository per
    entity exactly as it did with the in-memory implementation.
    """

    def __init__(self, model):
        self.model = model

    def add(self, obj):
        """Persist a new object."""
        db.session.add(obj)
        self._commit()

    def get(self, obj_id):
        """Return the object with that primary key, or ``None``."""
        if obj_id is None:
            return None
        return db.session.get(self.model, obj_id)

    def get_all(self):
        """Return every stored object of this model."""
        return db.session.query(self.model).all()

    def update(self, obj_id, data):
        """Apply ``data`` to the stored object, if it exists.

        The work goes through the model's own ``update()``, so unknown and
        protected keys are skipped and every value is validated — the same
        behaviour the in-memory repository has.
        """
        obj = self.get(obj_id)
        if obj:
            obj.update(data)
            self._commit()

    def delete(self, obj_id):
        """Delete the object with that primary key, if it exists."""
        obj = self.get(obj_id)
        if obj:
            db.session.delete(obj)
            self._commit()

    def get_by_attribute(self, attr_name, attr_value):
        """Return the first object whose attribute matches, or ``None``."""
        return db.session.query(self.model).filter_by(
            **{attr_name: attr_value}).first()

    @staticmethod
    def _commit():
        """Commit the session, turning constraint breaches into ValueError.

        The API layer already answers ``ValueError`` with a 400, so a unique
        or foreign-key violation reaches the client as a bad request rather
        than a 500.
        """
        try:
            db.session.commit()
        except IntegrityError as error:
            db.session.rollback()
            detail = str(getattr(error, 'orig', error))
            raise ValueError(
                'database constraint violated: {}'.format(detail)) from error
