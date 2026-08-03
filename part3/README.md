# HBnB Part 3 — Quick start

The Part 2 API, now with **JWT authentication**, **role-based access control**
and a **SQLAlchemy/SQLite database** instead of in-memory storage.

## 1. Start the app

```bash
cd part3
source venv/bin/activate     # the prompt gains a (venv) prefix
python run.py
```

Open <http://127.0.0.1:5000/api/v1/> for the Swagger UI. The tables are created
on first start, in `instance/development.db`.

## 2. Seed the first administrator — once

Registering a user needs an administrator token, and a token needs an
administrator, so the first one is inserted directly:

```bash
sqlite3 instance/development.db < sql/seed.sql
```

That creates `admin@hbnb.io` / `admin1234` plus three starter amenities.

## 3. Log in and use the token

```bash
# Get a token
curl -X POST http://127.0.0.1:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@hbnb.io", "password": "admin1234"}'

# Use it
TOKEN=<paste the access_token>
curl http://127.0.0.1:5000/api/v1/protected -H "Authorization: Bearer $TOKEN"
```

In the Swagger UI, click **Authorize** and enter `Bearer <token>`.

## 4. Test it — in a *second* terminal

Leave the server running and open a new terminal:

```bash
cd part3
source venv/bin/activate

python -m unittest discover -s tests -t .   # 154 unit + endpoint tests
./tests/api_curl_tests.sh                   # 68 checks over real HTTP
```

## 5. Quit

**Ctrl+C** in the server terminal, then `deactivate`.

Unlike Part 2, the data survives: it is in `instance/development.db`. Delete
that file to start over (then re-seed).

## Who can do what

| Action | Anonymous | Signed in | Owner / author | Admin |
|--------|-----------|-----------|----------------|-------|
| `GET` places, amenities, users, reviews | ✅ | ✅ | ✅ | ✅ |
| `POST /auth/login` | ✅ | ✅ | ✅ | ✅ |
| Create a place | ❌ | ✅ | — | ✅ |
| Edit a place | ❌ | ❌ | ✅ | ✅ |
| Create a review | ❌ | ✅ | — | ✅ |
| Edit / delete a review | ❌ | ❌ | ✅ | ✅ |
| Edit own name | ❌ | ✅ | ✅ | ✅ |
| Edit own email or password | ❌ | ❌ | ❌ | ✅ |
| Create a user | ❌ | ❌ | — | ✅ |
| Create / edit an amenity | ❌ | ❌ | — | ✅ |

Two extra rules on reviews: you cannot review a place you own, and you cannot
review the same place twice.

## Endpoints

| Method | Endpoint | Auth |
| ------ | -------- | ---- |
| POST | `/api/v1/auth/login` | public |
| GET | `/api/v1/protected` | token |
| POST | `/api/v1/users/` | admin |
| GET | `/api/v1/users/`, `/api/v1/users/<id>` | public |
| PUT | `/api/v1/users/<id>` | self or admin |
| POST, PUT | `/api/v1/amenities/`, `/api/v1/amenities/<id>` | admin |
| GET | `/api/v1/amenities/`, `/api/v1/amenities/<id>` | public |
| POST | `/api/v1/places/` | token |
| GET | `/api/v1/places/`, `/api/v1/places/<id>` | public |
| PUT | `/api/v1/places/<id>` | owner or admin |
| GET | `/api/v1/places/<id>/reviews` | public |
| POST | `/api/v1/reviews/` | token |
| GET | `/api/v1/reviews/`, `/api/v1/reviews/<id>` | public |
| PUT, DELETE | `/api/v1/reviews/<id>` | author or admin |

## What changed from Part 2

**Passwords.** `User.password` holds a bcrypt digest. `hash_password()` is the
only way to set it, and `password` is in the model's protected list, so a
plaintext value cannot reach the column through `update()`. It is never
returned by any endpoint.

**Tokens.** `POST /auth/login` returns a JWT carrying the user id as its
identity and `is_admin` as an extra claim, so authorisation checks need no
database round trip. Signing uses `SECRET_KEY` — **set it in the environment
for anything real**; the fallback in `config.py` is a published placeholder.

**Storage.** `SQLAlchemyRepository` replaces `InMemoryRepository` behind the
same `Repository` interface, which is why the switch touched only the facade's
imports. `UserRepository` adds `get_user_by_email` on top.

**Validation moved, but did not change.** Property setters became SQLAlchemy
`@validates` hooks, which fire on the same assignments — so a `PUT` is still
checked by exactly the same code as a `POST`.

## Layout

```text
app/api/v1/       endpoints, one module per resource, plus auth.py and
                  security.py (the shared is_admin / ownership helpers)
app/models/       SQLAlchemy models: User, Place, Review, Amenity
app/services/     HBnBFacade, and repositories/user_repository.py
app/persistence/  Repository interface, InMemory and SQLAlchemy versions
sql/              schema.sql, seed.sql, crud_checks.sql — the schema in raw SQL
docs/             er_diagram.md — the Mermaid ER diagram
tests/            unittest suite + api_curl_tests.sh
```

- [docs/er_diagram.md](docs/er_diagram.md) — entity-relationship diagram.
- [TESTING.md](TESTING.md) — testing report.

## Raw SQL

The schema is also maintained by hand, independently of the ORM:

```bash
sqlite3 hbnb.db < sql/schema.sql      # tables, keys, constraints
sqlite3 hbnb.db < sql/seed.sql        # admin + starter amenities
sqlite3 hbnb.db < sql/crud_checks.sql # CRUD and constraint checks
```

`crud_checks.sql` deliberately ends with three statements that must fail — a
duplicate email, a second review of the same place by the same user, and a
rating of 6. Seeing those three errors is the pass condition.

## If the venv is missing

On a fresh clone (`venv/` is not committed):

```bash
cd part3
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
