# HBnB Part 3

The part 2 API, plus logins, user roles and a real database.

Passwords are hashed. Logging in gives you a token, and you send that token
with any request that changes something. Data goes in SQLite instead of
memory, so it survives a restart.

## Run it

```bash
cd part3
source venv/bin/activate
python run.py
```

Go to <http://127.0.0.1:5000/api/v1/> for the Swagger page. The database file
is made on first start, at `instance/development.db`.

## Add the first admin

You need an admin account to create users, but you need an account to log in.
So the first admin goes straight into the database:

```bash
sqlite3 instance/development.db < sql/seed.sql
```

That gives you `admin@hbnb.io` with the password `admin1234`, plus three
amenities. You only do this once.

## Log in

```bash
curl -X POST http://127.0.0.1:5000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@hbnb.io", "password": "admin1234"}'
```

Copy the `access_token` from the reply and send it with the next request:

```bash
curl http://127.0.0.1:5000/api/v1/protected \
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

On the Swagger page, click **Authorize** and paste `Bearer YOUR_TOKEN_HERE`.

## Test it

Second terminal, server still running in the first:

```bash
cd part3
source venv/bin/activate

python -m unittest discover -s tests -t .   # 154 tests
./tests/api_curl_tests.sh                   # 68 checks with curl
```

## Stop it

Ctrl+C in the server terminal, then `deactivate`. To start fresh, delete
`instance/development.db` and add the admin again.

## Who can do what

| Action | Logged out | Logged in | Owner or author | Admin |
| ------ | ---------- | --------- | --------------- | ----- |
| Look at anything | yes | yes | yes | yes |
| Add a place or a review | no | yes | - | yes |
| Edit a place | no | no | yes | yes |
| Edit or delete a review | no | no | yes | yes |
| Change your own name | no | yes | yes | yes |
| Change your own email or password | no | no | no | yes |
| Add a user | no | no | - | yes |
| Add or edit an amenity | no | no | - | yes |

You cannot review your own place, and you cannot review the same place twice.

## Endpoints

| Method | Endpoint | Who |
| ------ | -------- | --- |
| POST | `/api/v1/auth/login` | anyone |
| GET | `/api/v1/protected` | token |
| POST | `/api/v1/users/` | admin |
| GET | `/api/v1/users/`, `/api/v1/users/<id>` | anyone |
| PUT | `/api/v1/users/<id>` | yourself, or admin |
| POST, PUT | `/api/v1/amenities/`, `/api/v1/amenities/<id>` | admin |
| GET | `/api/v1/amenities/`, `/api/v1/amenities/<id>` | anyone |
| POST | `/api/v1/places/` | token |
| GET | `/api/v1/places/`, `/api/v1/places/<id>` | anyone |
| PUT | `/api/v1/places/<id>` | owner, or admin |
| GET | `/api/v1/places/<id>/reviews` | anyone |
| POST | `/api/v1/reviews/` | token |
| GET | `/api/v1/reviews/`, `/api/v1/reviews/<id>` | anyone |
| PUT, DELETE | `/api/v1/reviews/<id>` | author, or admin |

## Folders

```text
app/api/v1/       the endpoints, plus auth.py and security.py
app/models/       User, Place, Review, Amenity as database tables
app/services/     the facade and the user repository
app/persistence/  the storage interface and its two versions
sql/              the schema and starting data as plain SQL
docs/             the database diagram
tests/            the tests
```

Storage moved from memory to SQLite, but both use the same `Repository`
interface, so only the facade's imports changed. Validation moved from
property setters to SQLAlchemy `@validates` hooks, which run on the same
assignments, so creating and updating still share one set of rules.

- [docs/er_diagram.md](docs/er_diagram.md) shows the tables and how they link.
- [TESTING.md](TESTING.md) has the test results.

## The SQL files

The schema is also written out by hand, separate from the code:

```bash
sqlite3 hbnb.db < sql/schema.sql       # make the tables
sqlite3 hbnb.db < sql/seed.sql         # admin user and amenities
sqlite3 hbnb.db < sql/crud_checks.sql  # try some queries
```

The last file ends with three statements meant to fail: a repeated email, a
second review of the same place by the same person, and a rating of 6. Seeing
those three errors means the constraints work.

## Warning about the secret key

`config.py` has a fallback `SECRET_KEY` for development. It is in the repo, so
anyone can read it and fake a token. Set a real one in the environment before
deploying anything.

## No venv?

```bash
cd part3
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
