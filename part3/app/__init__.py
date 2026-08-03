"""Application factory and shared extension instances.

The extensions are created here, unbound, and attached to an application
inside :func:`create_app`. Models and API modules import them from this
module, which is why those imports happen *inside* the factory — see the
comment there.
"""

from flask import Flask
from flask_bcrypt import Bcrypt
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_restx import Api
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
bcrypt = Bcrypt()
jwt = JWTManager()
cors = CORS()


def create_app(config_class="config.DevelopmentConfig"):
    """Build and configure the Flask application.

    Args:
        config_class: Import path of the configuration class to load.
            Defaults to ``config.DevelopmentConfig``.

    Returns:
        The configured Flask application instance.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    bcrypt.init_app(app)
    jwt.init_app(app)

    # The Part 4 web client is served from a different origin, so the browser
    # refuses to read our responses unless we say which origins may. Scoped to
    # /api/* and to a configured list rather than opened to everyone.
    cors.init_app(
        app,
        resources={r'/api/*': {'origins': app.config['CORS_ORIGINS']}}
    )

    # Imported here rather than at module level: the API modules import the
    # facade, which imports the models, which import ``db`` and ``bcrypt``
    # from this module. A top-level import would close that cycle.
    from app.api.v1.amenities import api as amenities_ns
    from app.api.v1.auth import api as auth_ns
    from app.api.v1.places import api as places_ns
    from app.api.v1.reviews import api as reviews_ns
    from app.api.v1.users import api as users_ns

    api = Api(
        app,
        version='1.0',
        title='HBnB API',
        description='HBnB Application API',
        doc='/api/v1/',
        authorizations={
            'Bearer': {
                'type': 'apiKey',
                'in': 'header',
                'name': 'Authorization',
                'description': "Type 'Bearer <your JWT token>'"
            }
        }
    )

    # The auth namespace mounts at /api/v1 so its routes land on
    # /api/v1/auth/login and /api/v1/protected.
    api.add_namespace(auth_ns, path='/api/v1')
    api.add_namespace(users_ns, path='/api/v1/users')
    api.add_namespace(amenities_ns, path='/api/v1/amenities')
    api.add_namespace(places_ns, path='/api/v1/places')
    api.add_namespace(reviews_ns, path='/api/v1/reviews')

    with app.app_context():
        db.create_all()

    return app
