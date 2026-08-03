# HBnB Evolution — Part 2: Business Logic and API

Implementation of the **Presentation** and **Business Logic** layers designed in
[part1/](../part1/), using Flask and flask-restx over an in-memory repository.

Authentication and role-based access control are out of scope here; they arrive
in Part 3 together with a database-backed persistence layer.

## Project structure

```text
part2/
├── app/
│   ├── __init__.py            # create_app(): Flask app + flask-restx Api factory
│   ├── api/                   # Presentation layer
│   │   ├── __init__.py
│   │   └── v1/                # Version 1 of the REST API
│   │       ├── __init__.py
│   │       ├── users.py
│   │       ├── places.py
│   │       ├── reviews.py
│   │       └── amenities.py
│   ├── models/                # Business Logic layer — entities
│   │   ├── __init__.py
│   │   ├── base_model.py      # BaseModel: id, timestamps, update, validators
│   │   ├── user.py
│   │   ├── place.py
│   │   ├── review.py
│   │   └── amenity.py
│   ├── services/              # Facade — the only door between layers
│   │   ├── __init__.py        # `facade` singleton
│   │   └── facade.py          # HBnBFacade
│   └── persistence/           # Persistence layer
│       ├── __init__.py
│       └── repository.py      # Repository (ABC) + InMemoryRepository
├── tests/
│   ├── base.py                # APITestCase: fresh client + fixtures
│   ├── test_models.py         # Business Logic layer, no HTTP
│   ├── test_users.py
│   ├── test_amenities.py
│   ├── test_places.py
│   ├── test_reviews.py
│   └── api_curl_tests.sh      # Black-box tests over real HTTP
├── run.py                     # Entry point
├── config.py                  # Environment-specific settings
├── requirements.txt           # Python dependencies
├── TESTING.md                 # Testing report
└── README.md
```

| Path | Purpose |
| ------ | --------- |
| `app/__init__.py` | Application factory: builds the Flask app, loads config, mounts the flask-restx `Api` with Swagger docs at `/api/v1/`, registers the four namespaces. |
| `app/api/v1/` | One module per resource, each exposing a flask-restx namespace. |
| `app/models/` | Entity classes holding attributes, validation and relationships. |
| `app/services/facade.py` | `HBnBFacade` — single entry point for business operations; owns one repository per entity. |
| `app/services/__init__.py` | Creates the `facade` singleton shared by the whole application. |
| `app/persistence/repository.py` | `Repository` abstract interface + `InMemoryRepository` (dict-backed). |
| `run.py` | Runs the development server. |
| `config.py` | `Config` / `DevelopmentConfig` (`SECRET_KEY`, `DEBUG`). |

## Architecture

Three layers, each depending only on the one below, with the **Facade** as the
single crossing point:

```text
Presentation (app/api/v1)  ->  Facade (app/services)  ->  Persistence (app/persistence)
                                      |
                               Models (app/models)
```

- **Facade pattern** — API resources call `facade.create_user(...)` and never
  touch models or repositories directly. Endpoint code stays free of business
  rules and storage details.
- **Repository pattern** — `InMemoryRepository` implements the abstract
  `Repository` interface, so Part 3 can drop in a SQLAlchemy-backed repository
  without changing the facade's callers.
- **Singleton facade** — `app/services/__init__.py` instantiates `HBnBFacade`
  once, so every request shares the same in-memory storage.

The facade also **translates between identifiers and entities**. The API speaks
in ids (`owner_id`, `user_id`, `place_id`, a list of amenity ids); the models
hold real objects. The facade resolves each id and raises `ValueError` when one
does not, which is what makes referential integrity a single, central concern.

## Business Logic layer

Every entity inherits from `BaseModel`, which supplies:

- `id` — a UUID4 stored as a **string**, so it survives a round-trip through
  any repository unchanged;
- `created_at` / `updated_at` — set on creation, `updated_at` refreshed by
  `save()`;
- `update(data)` — applies a dictionary of new values and refreshes
  `updated_at`, skipping unknown keys and refusing to overwrite `id`,
  `created_at` or `updated_at`;
- `validate_string()` / `validate_number()` — the shared validation helpers.

### Entities and rules

| Entity | Attributes | Rules |
| -------- | ----------- | ------- |
| `User` | `first_name`, `last_name`, `email`, `is_admin` | Names required, ≤ 50 chars. Email required, valid format, unique. `is_admin` boolean, defaults `False`. |
| `Place` | `title`, `description`, `price`, `latitude`, `longitude`, `owner` | Title required, ≤ 100 chars. Description optional. Price positive. Latitude in `[-90, 90]`, longitude in `[-180, 180]`. Owner an existing `User`. |
| `Review` | `text`, `rating`, `place`, `user` | Text required. Rating a whole number in `[1, 5]`. Place and user existing entities. |
| `Amenity` | `name` | Required, ≤ 50 chars. |

Validation lives in **property setters**, not in the constructors. That is the
one decision the rest of the layer rests on: because `update()` assigns through
`setattr`, a `PUT` is validated by exactly the same code as a `POST`, and no
rule is ever written twice.

> On `price`: the task brief describes it as "a positive value" in the entity
> specification and as "non-negative" in the Place-endpoint task. This
> implementation follows the entity specification and rejects `0`.

### Relationships

- **User → Place** (one-to-many): `place.owner` is a `User`; `user.places`
  lists what they own. Reassigning `place.owner` moves the place between the
  two users' lists.
- **Place → Review** (one-to-many): `place.reviews`, and `user.reviews` for the
  author. Building a `Review` registers it on both sides; `review.delete()`
  detaches it from both.
- **Place ↔ Amenity** (many-to-many): `place.amenities` and `amenity.places`,
  kept in step by `add_amenity()` / `remove_amenity()` / `set_amenities()`.

The `add_*` helpers ignore an object already present, so registering a
relationship twice never duplicates it.

### Using the classes directly

```python
from app.models.amenity import Amenity
from app.models.place import Place
from app.models.review import Review
from app.models.user import User

owner = User(first_name="Alice", last_name="Smith",
             email="alice.smith@example.com")

place = Place(title="Cozy Apartment", description="A nice place to stay",
              price=100.0, latitude=37.7749, longitude=-122.4194, owner=owner)

place.add_amenity(Amenity(name="Wi-Fi"))
Review(text="Great stay!", rating=5, place=place, user=owner)

place in owner.places        # True — the owner gained the place
len(place.reviews)           # 1  — the review registered itself
place.amenities[0].places    # [place] — the many-to-many holds both ways

place.update({"price": 150.0})   # validated, and refreshes updated_at
place.update({"price": -1})      # ValueError: price must be a positive value
```

## API

Swagger UI: <http://127.0.0.1:5000/api/v1/>.

| Method | Endpoint | Success | Errors |
| -------- | ---------- | --------- | -------- |
| POST | `/api/v1/users/` | 201 | 400 invalid input / email taken |
| GET | `/api/v1/users/` | 200 | — |
| GET | `/api/v1/users/<user_id>` | 200 | 404 |
| PUT | `/api/v1/users/<user_id>` | 200 | 400, 404 |
| POST | `/api/v1/amenities/` | 201 | 400 |
| GET | `/api/v1/amenities/` | 200 | — |
| GET | `/api/v1/amenities/<amenity_id>` | 200 | 404 |
| PUT | `/api/v1/amenities/<amenity_id>` | 200 | 400, 404 |
| POST | `/api/v1/places/` | 201 | 400 |
| GET | `/api/v1/places/` | 200 | — |
| GET | `/api/v1/places/<place_id>` | 200 | 404 |
| PUT | `/api/v1/places/<place_id>` | 200 | 400, 404 |
| GET | `/api/v1/places/<place_id>/reviews` | 200 | 404 |
| POST | `/api/v1/reviews/` | 201 | 400 |
| GET | `/api/v1/reviews/` | 200 | — |
| GET | `/api/v1/reviews/<review_id>` | 200 | 404 |
| PUT | `/api/v1/reviews/<review_id>` | 200 | 400, 404 |
| DELETE | `/api/v1/reviews/<review_id>` | 200 | 404 |

`DELETE` exists only for reviews; users, places and amenities are never removed
in Part 2.

### Serialisation

Responses are shaped to the caller's need rather than dumped whole:

- **Listings** stay short — a place in `GET /places/` carries only `id`,
  `title`, `latitude` and `longitude`.
- **Detail views expand their relations** — `GET /places/<place_id>` returns
  the owner's `first_name`, `last_name` and `email` nested under `owner`, the
  full `amenities`, and the `reviews` with their author's id.
- **Creation echoes the flat form** — `POST /places/` answers with `owner_id`
  rather than a nested owner, mirroring what was sent.

```jsonc
// GET /api/v1/places/<place_id>
{
  "id": "39b5ca84-...",
  "title": "Cozy Apartment",
  "description": "A nice place to stay",
  "price": 100.0,
  "latitude": 37.7749,
  "longitude": -122.4194,
  "owner": {
    "id": "c53f1958-...",
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@example.com"
  },
  "amenities": [{ "id": "408264b2-...", "name": "Wi-Fi" }],
  "reviews": [
    { "id": "9a1698f8-...", "text": "Great place to stay!", "rating": 5,
      "user_id": "c53f1958-..." }
  ]
}
```

### `POST` and `PUT` differ on required fields

`POST` requires the full set of attributes. `PUT` accepts a partial body and
changes only the keys present, which is why
`PUT /places/<id> {"price": 200.0}` is enough to reprice a place. Values that
are present are validated either way.

## Setup

Requires Python 3.9+.

```bash
cd part2
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Running

```bash
python run.py
```

The app serves on <http://127.0.0.1:5000>, with the Swagger UI at
<http://127.0.0.1:5000/api/v1/>.

```bash
curl -X POST http://127.0.0.1:5000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@example.com"}'
```

## Testing

```bash
# 105 unit and endpoint tests
python -m unittest discover -s tests -t .

# 55 black-box checks over HTTP (start `python run.py` first)
./tests/api_curl_tests.sh
```

Both suites pass in full. See [TESTING.md](TESTING.md) for the report: what is
validated where, the observed request/response pairs, and the edge cases
covered.

## Status

Complete for Part 2. The four entities, the facade and all API endpoints are
implemented, validated and tested. Storage is in-memory, so data is lost when
the process stops — Part 3 swaps `InMemoryRepository` for a SQLAlchemy-backed
one and adds JWT authentication.
