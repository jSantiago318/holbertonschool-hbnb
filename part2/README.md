# HBnB Part 2

A REST API built with Flask. It handles users, places, reviews and amenities.

Data is kept in memory, so everything is lost when you stop the server.
Part 3 replaces that with a database.

## Run it

```bash
cd part2
source venv/bin/activate
python run.py
```

Go to <http://127.0.0.1:5000/api/v1/>. That is the Swagger page, where you can
try every endpoint in the browser.

The plain address <http://127.0.0.1:5000/> shows a 404. That is normal. There
is nothing at the root, everything lives under `/api/v1/`.

## Test it

Open a second terminal and leave the server running in the first one.

```bash
cd part2
source venv/bin/activate

./tests/api_curl_tests.sh                    # 55 checks with curl
python -m unittest discover -s tests -t .    # 105 tests
```

Or send one request yourself:

```bash
curl -X POST http://127.0.0.1:5000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{"first_name": "John", "last_name": "Doe", "email": "john@example.com"}'
```

## Stop it

Press Ctrl+C in the server terminal, then run `deactivate`.

## Endpoints

| Method | Endpoint |
| ------ | -------- |
| POST, GET | `/api/v1/users/` |
| GET, PUT | `/api/v1/users/<user_id>` |
| POST, GET | `/api/v1/amenities/` |
| GET, PUT | `/api/v1/amenities/<amenity_id>` |
| POST, GET | `/api/v1/places/` |
| GET, PUT | `/api/v1/places/<place_id>` |
| GET | `/api/v1/places/<place_id>/reviews` |
| POST, GET | `/api/v1/reviews/` |
| GET, PUT, DELETE | `/api/v1/reviews/<review_id>` |

Only reviews can be deleted.

## Folders

```text
app/api/v1/       the endpoints, one file per resource
app/models/       User, Place, Review, Amenity
app/services/     the facade, the only link between the layers
app/persistence/  where objects are stored
tests/            the tests
```

The API never touches the models or storage directly. It goes through the
facade. That way part 3 could swap memory for a database without changing the
endpoints.

Validation lives in the models, in property setters. So creating and updating
an object both get checked by the same code.

See [TESTING.md](TESTING.md) for test results.

## No venv?

```bash
cd part2
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
