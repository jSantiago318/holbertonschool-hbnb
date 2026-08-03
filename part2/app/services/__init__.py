"""Business Logic services package.

``facade`` is used as a singleton so the whole application shares one set of
repositories.
"""

from app.services.facade import HBnBFacade

facade = HBnBFacade()
