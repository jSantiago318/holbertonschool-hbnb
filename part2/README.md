# HBnB Part 2 — Quick start

A JSON API (Flask + flask-restx) over an in-memory repository. No web pages —
everything is JSON.

## 1. Start the app

```bash
cd part2
source venv/bin/activate     # the prompt gains a (venv) prefix
python run.py
```

Open <http://127.0.0.1:5000/api/v1/> — that is the Swagger UI, where every
endpoint can be tried in the browser.

`http://127.0.0.1:5000/` on its own shows **404 Not Found**. That is expected:
nothing is mounted at the root, the API lives under `/api/v1/`.

## 2. Test it — in a *second* terminal

Leave the server running in the first terminal and open a new one:

```bash
cd part2
source venv/bin/activate

./tests/api_curl_tests.sh                    # 55 checks over real HTTP
python -m unittest discover -s tests -t .    # 105 unit + endpoint tests
```

Or send a single request by hand:

```bash
curl -X POST http://127.0.0.1:5000/api/v1/users/ \
  -H "Content-Type: application/json" \
  -d '{"first_name": "John", "last_name": "Doe", "email": "john.doe@example.com"}'

curl http://127.0.0.1:5000/api/v1/users/
```

## 3. Quit

In the server terminal press **Ctrl+C**, then:

```bash
deactivate
```

Storage is in-memory, so everything created is gone once the server stops.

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

`DELETE` exists only for reviews.

## Layout

```text
app/api/v1/       endpoints, one module per resource
app/models/       User, Place, Review, Amenity (validation + relationships)
app/services/     HBnBFacade — the only door between the layers
app/persistence/  InMemoryRepository (SQLAlchemy in Part 3)
tests/            unittest suite + api_curl_tests.sh
```

See [TESTING.md](TESTING.md) for the testing report.

## If the venv is missing

On a fresh clone (`venv/` is not committed):

```bash
cd part2
/usr/bin/python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
