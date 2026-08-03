# HBnB Part 3 — Testing report

Three suites, checking different things:

| Suite | Command | Checks |
| ----- | ------- | ------ |
| `unittest` (154 tests) | `python -m unittest discover -s tests -t .` | Models, password hashing, relationships and every endpoint through Flask's test client. |
| cURL (68 checks) | `./tests/api_curl_tests.sh` (server running, admin seeded) | The same endpoints black-box over real HTTP, including every refusal. |
| Raw SQL | `sqlite3 hbnb.db < sql/crud_checks.sql` | The hand-written schema: CRUD plus the three constraints that must reject. |

All three pass. PEP 8 is clean
(`python -m pycodestyle app/ tests/ run.py config.py`).

```text
$ python -m unittest discover -s tests -t .
Ran 154 tests in 2.71s
OK

$ ./tests/api_curl_tests.sh
passed: 68   failed: 0
```

## Where each rule is enforced

Validation still lives in the **model layer**, now in SQLAlchemy `@validates`
hooks rather than property setters. They fire on the same assignments, so a
rule is enforced identically whether a value arrives through a constructor
(`POST`) or through `BaseModel.update()` (`PUT`). Authorisation is the
API layer's job, because only it knows who is calling.

| Rule | Enforced in |
| ---- | ----------- |
| Names, email format, title, price, coordinates, rating, amenity name | `@validates` hooks on the models |
| Email unique, amenity name unique, one review per user per place | Database constraints, with a friendlier check first in the API |
| Password is stored hashed, never returned | `User.hash_password` plus the `_PROTECTED` list |
| Who may create, edit or delete what | `@jwt_required()` and `app/api/v1/security.py` |

## Security properties covered

**Passwords never round-trip.** `test_the_password_is_stored_hashed` logs in
successfully to prove the digest verifies, then asserts no user representation
returned by the API carries a `password` key.

**A plaintext password cannot reach the column.**
`test_update_cannot_write_a_plaintext_password` calls
`user.update({'password': 'plaintext!'})` and asserts the digest is unchanged
and the plaintext does *not* verify — `password` is in the model's protected
list, so the only way in is `hash_password()`.

**Salting works.** Two users given the same password get different digests
(`test_two_users_with_the_same_password_get_different_hashes`).

**Passwords are not stripped.** A password of `'  spaced  '` verifies with the
spaces and fails without them — leading and trailing whitespace are
legitimate password characters, so `hash_password` deliberately skips the
`validate_string` helper the other fields use.

**Login does not leak which accounts exist.**
`test_unknown_email_and_wrong_password_are_indistinguishable` asserts a wrong
password and an unknown email produce byte-identical responses.

**Identity comes from the token, not the payload.** A client that posts
`owner_id` when creating a place, or `user_id` when creating a review, is
ignored — the caller is recorded instead. Covered by
`test_the_owner_is_taken_from_the_token_not_the_payload` and
`test_the_author_is_taken_from_the_token_not_the_payload`.

**Ownership cannot be transferred sideways.** `PUT /places/<id>` drops
`owner_id`, and `PUT /reviews/<id>` drops `user_id` and `place_id`, so no
edit can move a record to someone else. An administrator moderating a place
does not become its owner (`test_moderating_a_place_does_not_steal_it`).

**The signing key is long enough.** PyJWT warns when an HMAC-SHA256 key is
under 32 bytes; the original `'default_secret_key'` placeholder was 18 and
raised `InsecureKeyLengthWarning` on every token. The fallback is now 64
characters, and the README says plainly that it is a published placeholder
that a real deployment must override.

## Authorisation matrix, as tested

Each cell below is an assertion in the suite.

| Actor | Create user | Create amenity | Edit others' place | Edit others' review | Edit own email |
| ----- | ----------- | -------------- | ------------------ | ------------------- | -------------- |
| Anonymous | 401 | 401 | 401 | 401 | 401 |
| Signed in | 403 | 403 | 403 | 403 | 400 |
| Admin | 201 | 201 | 200 | 200 | 200 |

The two review-specific rules:

| Attempt | Response |
| ------- | -------- |
| Review a place you own | `400 You cannot review your own place` |
| Review the same place twice | `400 You have already reviewed this place` |
| Two different users review one place | `201` |
| Re-review after deleting your own review | `201` |

That last one matters: the "already reviewed" check is against live rows, not
a historical flag, so deleting a review genuinely frees the slot
(`test_deleting_a_review_frees_the_one_review_rule`).

## Database-level checks

Some rules are asserted twice — once through the API and once against the
constraint itself, because an API check that is not backed by a constraint is
only a convention.

- `test_name_is_unique_in_the_database` inserts two amenities with the same
  name straight through the session and asserts the commit raises.
- `test_a_user_can_review_a_place_only_once` does the same for the composite
  `UNIQUE (user_id, place_id)`.
- `test_foreign_keys_are_written_on_commit` asserts `review.user_id` and
  `review.place_id` are populated from the relationship after a flush — the
  ORM relationship and the foreign key agree.

`sql/crud_checks.sql` covers the same ground against the hand-written schema,
where the last three statements are *expected* to fail:

```text
--- CONSTRAINT: a duplicate email must be rejected ---
Runtime error near line 74: UNIQUE constraint failed: users.email (19)
--- CONSTRAINT: a second review of the same place by the same user ---
Runtime error near line 82: UNIQUE constraint failed: reviews.user_id, reviews.place_id (19)
--- CONSTRAINT: a rating outside 1..5 must be rejected ---
Runtime error near line 91: CHECK constraint failed: rating BETWEEN 1 AND 5 (19)
```

## Issues found and fixed while testing

- **`InsecureKeyLengthWarning` on every token.** The placeholder `SECRET_KEY`
  was 18 bytes, under the 32-byte floor for HMAC-SHA256. Lengthened, and
  documented as a placeholder rather than a secret.
- **Test fixtures collided on the unique email.** Several model tests built
  more than one user with the default address; the first session flush hit
  `UNIQUE constraint failed: users.email`. The fixture now numbers the
  addresses — a good failure, since it was the constraint doing its job.
- **One assertion tested the fixture, not the code.** `make_user` returns the
  plaintext password so the caller can log in afterwards, so asserting
  `'password' not in user` was checking the helper. Rewritten to assert
  against the API's own response instead.
- **Two lines over 79 characters**, caught by `pycodestyle` and reflowed.

## Known limitations

`GET /api/v1/users/` is public and lists every user's email. The task brief
does not place it behind a token, so it is left as specified — but on a real
deployment it is an address-harvesting endpoint and would want restricting.

`db.create_all()` runs on start-up, which is convenient for SQLite in
development but is not a migration story. A production deployment would use
Alembic; the hand-written `sql/schema.sql` is the authority in the meantime.
