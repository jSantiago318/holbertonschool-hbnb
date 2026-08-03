"""Repository holding the queries that are specific to users."""

from app.models.user import User
from app.persistence.repository import SQLAlchemyRepository


class UserRepository(SQLAlchemyRepository):
    """``SQLAlchemyRepository`` for ``User``, plus user-only lookups.

    Keeping ``get_user_by_email`` here rather than in the generic repository
    is what the repository pattern is for: the query is meaningful only for
    users, and login should not have to know how that lookup is expressed.
    """

    def __init__(self):
        super().__init__(User)

    def get_user_by_email(self, email):
        """Return the user registered with that email, or ``None``."""
        return self.model.query.filter_by(email=email).first()
