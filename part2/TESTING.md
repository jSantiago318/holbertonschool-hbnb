# HBnB Part 2 — Testing report

Two suites cover the implementation, and they check different things:

| Suite | Command | Checks |
| ------- | --------- | -------- |
| `unittest` (105 tests) | `python -m unittest discover -s tests -t .` | Entity validation and relationships in isolation, then every endpoint through Flask's test client. |
| cURL (55 checks) | `./tests/api_curl_tests.sh` (server running) | The same endpoints black-box, over real HTTP, exactly as a client sees them. |

Both suites pass in full. PEP 8 is clean (`python -m pycodestyle app/ tests/ run.py config.py`).

```text
$ python -m unittest discover -s tests -t .
Ran 105 tests in 0.341s
OK

$ ./tests/api_curl_tests.sh
passed: 55   failed: 0
```

## Where validation happens

Validation lives in the **model layer**, in property setters, so a rule is
enforced identically whether the value arrives through a constructor
(`POST`) or through `BaseModel.update()` (`PUT`). The API layer only
translates the resulting `ValueError` into a `400`.

| Entity | Rule |
| -------- | ------ |
| `User` | `first_name`, `last_name` non-empty, ≤ 50 chars |
| `User` | `email` non-empty and matching `^[^@\s]+@[^@\s]+\.[^@\s]+$` |
| `User` | `email` unique — checked by the API against the repository |
| `User` | `is_admin` is a boolean, defaults to `False` |
| `Place` | `title` non-empty, ≤ 100 chars; `description` optional |
| `Place` | `price` a positive number |
| `Place` | `latitude` in `[-90, 90]`, `longitude` in `[-180, 180]` |
| `Place` | `owner` an existing `User`; `amenities` existing `Amenity` objects |
| `Review` | `text` non-empty |
| `Review` | `rating` a whole number in `[1, 5]` |
| `Review` | `user_id` and `place_id` resolve to existing entities |
| `Amenity` | `name` non-empty, ≤ 50 chars |

Two details worth calling out:

- `bool` subclasses `int` in Python, so `validate_number` rejects `True`
  explicitly rather than accepting it as `1`.
- `rating` rejects `4.5`; a float that is not whole is not a rating.

## Observed responses

Everything below is verbatim output from a running server.

### Users

`POST /api/v1/users/` — valid → **201**

```json
{
  "id": "c53f1958-b66a-43cb-93fa-21fb0203024c",
  "first_name": "John",
  "last_name": "Doe",
  "email": "doc.john2@example.com"
}
```

`POST /api/v1/users/` with `{"first_name": "", "last_name": "", "email": "invalid-email"}` → **400**

```json
{ "error": "first_name is required" }
```

`POST /api/v1/users/` with `last_name` omitted → **400**, rejected by
flask-restx before reaching the facade (`@api.expect(user_model, validate=True)`):

```json
{
  "errors": { "last_name": "'last_name' is a required property" },
  "message": "Input payload validation failed"
}
```

`POST /api/v1/users/` reusing a registered email → **400**

```json
{ "error": "Email already registered" }
```

`GET /api/v1/users/does-not-exist` → **404**

```json
{ "error": "User not found" }
```

### Amenities

`POST /api/v1/amenities/` → **201**

```json
{ "id": "408264b2-61c5-468a-abd0-8822a01ffdae", "name": "Wi-Fi" }
```

`PUT /api/v1/amenities/<id>` → **200** — `{"message": "Amenity updated successfully"}`.

### Places

`POST /api/v1/places/` → **201** (flat, with `owner_id`)

```json
{
  "id": "39b5ca84-a83a-4bf7-86e7-0988325488fc",
  "title": "Cozy Apartment",
  "description": "A nice place to stay",
  "price": 100.0,
  "latitude": 37.7749,
  "longitude": -122.4194,
  "owner_id": "c53f1958-b66a-43cb-93fa-21fb0203024c"
}
```

`GET /api/v1/places/<id>` → **200**, with the owner, amenities and reviews
expanded — this is the data-serialisation requirement of the task:

```json
{
  "id": "39b5ca84-a83a-4bf7-86e7-0988325488fc",
  "title": "Cozy Apartment",
  "description": "A nice place to stay",
  "price": 100.0,
  "latitude": 37.7749,
  "longitude": -122.4194,
  "owner": {
    "id": "c53f1958-b66a-43cb-93fa-21fb0203024c",
    "first_name": "John",
    "last_name": "Doe",
    "email": "doc.john2@example.com"
  },
  "amenities": [
    { "id": "408264b2-61c5-468a-abd0-8822a01ffdae", "name": "Wi-Fi" }
  ],
  "reviews": [
    {
      "id": "9a1698f8-d8a2-412b-89d2-d5c1096edfda",
      "text": "Great place to stay!",
      "rating": 5,
      "user_id": "c53f1958-b66a-43cb-93fa-21fb0203024c"
    }
  ]
}
```

Rejected payloads, each → **400**:

| Input | Response |
| ------- | ---------- |
| `"price": -5` | `{"error": "price must be a positive value"}` |
| `"latitude": 91.0` | `{"error": "latitude must be between -90.0 and 90.0"}` |
| `"owner_id": "nope"` | `{"error": "owner_id does not reference an existing user"}` |
| `{"title": "X"}` | `{"error": "Missing required field(s): price, latitude, longitude, owner_id"}` |

### Reviews

`POST /api/v1/reviews/` → **201**

```json
{
  "id": "9a1698f8-d8a2-412b-89d2-d5c1096edfda",
  "text": "Great place to stay!",
  "rating": 5,
  "user_id": "c53f1958-b66a-43cb-93fa-21fb0203024c",
  "place_id": "39b5ca84-a83a-4bf7-86e7-0988325488fc"
}
```

`POST /api/v1/reviews/` with `"rating": 6` → **400** —
`{"error": "rating must be between 1 and 5"}`.

`GET /api/v1/places/<place_id>/reviews` → **200**

```json
[
  {
    "id": "9a1698f8-d8a2-412b-89d2-d5c1096edfda",
    "text": "Great place to stay!",
    "rating": 5
  }
]
```

`DELETE /api/v1/reviews/<id>` → **200**, then a `GET` on the same id → **404**.

## Edge cases covered

**Boundaries.** `latitude` ±90 and `longitude` ±180 are accepted; ±90.1 and
±180.1 are rejected. `rating` 1 and 5 are accepted; 0 and 6 are rejected.
Names of exactly 50 characters pass, 51 fail.

**Empty vs. missing.** `""` and `"   "` are rejected the same way as a missing
value — strings are stripped before the emptiness check, so whitespace is not a
name.

**Distinguishing 404 from an empty result.** `GET /places/<id>/reviews` answers
`200 []` for a place with no reviews and `404` for a place that does not exist.
`get_reviews_by_place` returns `None` rather than `[]` in the second case so
the endpoint can tell them apart.

**Referential integrity.** A place cannot be created for an unknown owner, and
a review cannot be created for an unknown user or place — the facade resolves
every id before building the entity, and raises if one does not resolve.

**Deletion keeps both sides consistent.** `DELETE /reviews/<id>` detaches the
review from the place and from its author, so the place's review list no
longer shows it. Covered by
`test_delete_review_detaches_it_from_its_place`.

**Updates re-run validation.** `PUT` with `{"latitude": 200.0}` is rejected
even though creation had already succeeded, because the property setter runs
again on update.

**Reassignment moves relationships.** Changing a place's `owner_id` removes it
from the previous owner's list and adds it to the new one, rather than leaving
it in both.

**Immutable identity.** `update()` skips `id`, `created_at` and `updated_at`,
so a client cannot forge them through a `PUT`.

## Issues found and fixed while testing

- **Constructor-only validation would have left `PUT` unguarded.** The first
  sketch validated inside `__init__`. Moving every rule into property setters
  meant `BaseModel.update()` — which uses `setattr` — gets the same checks for
  free, instead of duplicating them in the facade.
- **`True` passed as a valid price.** `isinstance(True, int)` is `True` in
  Python, so `validate_number` needed an explicit `bool` rejection.
- **Adding a review twice duplicated it.** `Review.__init__` registers itself
  on its place, and the task's own example then calls `place.add_review(review)`
  again. The `add_*` helpers now ignore an object that is already in the
  collection, so both styles yield one review.
- **Four lines exceeded 79 characters.** Caught by `pycodestyle` and shortened.

## Known limitation

The repository is in-memory, so all data is lost when the process stops, and
the `facade` singleton is shared across `create_app()` calls within one
process. `HBnBFacade.reset()` exists for that reason and is called in
`tests/base.py` `setUp`. Part 3 replaces the repository with a SQLAlchemy-backed
one.
