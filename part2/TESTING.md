# Part 2 testing

Two sets of tests.

| Set | Command | What it covers |
| --- | ------- | -------------- |
| unittest, 105 tests | `python -m unittest discover -s tests -t .` | The models on their own, then every endpoint through Flask's test client. |
| curl, 55 checks | `./tests/api_curl_tests.sh` (server must be running) | The same endpoints over real HTTP. |

Both pass. `python -m pycodestyle app/ tests/ run.py config.py` is clean.

```text
$ python -m unittest discover -s tests -t .
Ran 105 tests in 0.341s
OK

$ ./tests/api_curl_tests.sh
passed: 55   failed: 0
```

## What gets checked

Validation is done in the models, inside property setters. Because `update()`
assigns through the same setters, a PUT gets the same checks as a POST. The
API layer only turns the resulting error into a 400.

| Model | Rules |
| ----- | ----- |
| User | first name and last name required, 50 characters max |
| User | email required, must look like an email, must be unique |
| User | is_admin must be true or false, defaults to false |
| Place | title required, 100 characters max, description optional |
| Place | price must be positive |
| Place | latitude between -90 and 90, longitude between -180 and 180 |
| Place | owner must be a real user, amenities must be real amenities |
| Review | text required |
| Review | rating must be a whole number from 1 to 5 |
| Review | user and place must exist |
| Amenity | name required, 50 characters max |

Two small ones. In Python `True` counts as the number 1, so the number check
rejects booleans on purpose. And a rating of 4.5 is rejected, since a rating
has to be a whole number.

## Some real responses

Creating a user:

```json
{
  "id": "c53f1958-b66a-43cb-93fa-21fb0203024c",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john@example.com"
}
```

Getting one place back with its owner, amenities and reviews filled in:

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
    "email": "john@example.com"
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

Bad input, all answered with 400:

| Sent | Got back |
| ---- | -------- |
| `"first_name": ""` | `{"error": "first_name is required"}` |
| `"email": "invalid-email"` | `{"error": "email must be a valid email address"}` |
| `"price": -5` | `{"error": "price must be a positive value"}` |
| `"latitude": 91.0` | `{"error": "latitude must be between -90.0 and 90.0"}` |
| `"owner_id": "nope"` | `{"error": "owner_id does not reference an existing user"}` |
| `"rating": 6` | `{"error": "rating must be between 1 and 5"}` |
| an email already in use | `{"error": "Email already registered"}` |
| a missing required field | flask-restx says which one is missing |

Asking for something that is not there gives 404, for example
`{"error": "User not found"}`.

## Edge cases

Limits. Latitude of exactly 90 and longitude of exactly 180 are accepted,
90.1 and 180.1 are not. Ratings of 1 and 5 work, 0 and 6 do not. A 50
character name passes, 51 fails.

Blank versus missing. `""` and `"   "` are both rejected, same as leaving the
field out. Strings get trimmed before the blank check, so spaces are not a
name.

Empty list versus missing thing. `GET /places/<id>/reviews` gives 200 and an
empty list for a place with no reviews, and 404 for a place that does not
exist. Those are different answers on purpose.

Links stay correct. Deleting a review takes it off the place and off the
author. Changing a place's owner moves it from one user's list to the other's,
instead of leaving it in both.

Updates get checked again. A PUT with `"latitude": 200.0` is rejected, even
though the place was created fine, because the setter runs again.

Ids cannot be faked. `update()` skips `id`, `created_at` and `updated_at`, so
a PUT cannot change them.

## Problems found while writing the tests

Validating inside `__init__` only would have left PUT unchecked. Moving the
rules into property setters means `update()` gets them too, since it uses
`setattr`.

`True` was passing as a valid price, because `isinstance(True, int)` is true
in Python. The number check now rejects booleans first.

Adding a review twice put it in the list twice. The `add_*` methods now ignore
anything already in the list.

Four lines were over 79 characters. pycodestyle caught them.

## Known limit

Everything is stored in memory, so it is gone when the server stops. Part 3
replaces that with a database.
