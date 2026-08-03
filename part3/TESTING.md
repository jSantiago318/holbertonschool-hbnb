# Part 3 testing

Three sets of tests.

| Set | Command | What it covers |
| --- | ------- | -------------- |
| unittest, 154 tests | `python -m unittest discover -s tests -t .` | Models, password hashing, table links, and every endpoint. |
| curl, 68 checks | `./tests/api_curl_tests.sh` (server running, admin added) | The same endpoints over real HTTP, including every refusal. |
| SQL | `sqlite3 hbnb.db < sql/crud_checks.sql` | The hand written schema and its constraints. |

All three pass. `python -m pycodestyle app/ tests/ run.py config.py` is clean.

```text
$ python -m unittest discover -s tests -t .
Ran 154 tests in 2.71s
OK

$ ./tests/api_curl_tests.sh
passed: 68   failed: 0
```

## Where each rule lives

| Rule | Where it is enforced |
| ---- | -------------------- |
| Names, email, title, price, coordinates, rating | `@validates` hooks on the models |
| Email unique, amenity name unique, one review per person per place | Database constraints, with a friendlier check first in the API |
| Password stored hashed, never sent back | `User.hash_password` and the protected field list |
| Who is allowed to do what | `@jwt_required()` and `app/api/v1/security.py` |

Validation moved from property setters to `@validates` hooks. They fire on the
same assignments, so creating and updating still share one set of rules.

## Password and login tests

The password is never sent back. One test logs in successfully to prove the
stored hash works, then checks no response from the API contains a password.

A plain password cannot get into the database. `user.update({'password': ...})`
leaves the hash untouched, because `password` is in the model's protected list.
The only way in is `hash_password()`.

Two people with the same password get different hashes, because bcrypt salts
each one.

Passwords keep their spaces. A password of `"  spaced  "` works with the
spaces and fails without them. Other fields get trimmed, passwords do not.

Login does not leak who has an account. A wrong password and an unknown email
give exactly the same reply, so you cannot use the login page to find out who
is registered.

## Permission tests

Who you are comes from the token, not from what you send. If you post an
`owner_id` when creating a place, or a `user_id` when writing a review, it is
ignored and you are recorded instead.

Things cannot be handed to someone else. Editing a place drops `owner_id` from
the request, and editing a review drops `user_id` and `place_id`. An admin who
edits someone's place does not become its owner.

The table below is a summary of what the tests check.

| Who | Add a user | Add an amenity | Edit someone else's place | Edit someone else's review | Change own email |
| --- | ---------- | -------------- | ------------------------- | -------------------------- | ---------------- |
| Not logged in | 401 | 401 | 401 | 401 | 401 |
| Logged in | 403 | 403 | 403 | 403 | 400 |
| Admin | 201 | 201 | 200 | 200 | 200 |

The two review rules:

| Attempt | Reply |
| ------- | ----- |
| Review a place you own | 400, "You cannot review your own place" |
| Review the same place twice | 400, "You have already reviewed this place" |
| Two people review one place | 201 |
| Review again after deleting your own review | 201 |

That last one matters. The check looks at reviews that actually exist, not at
some flag, so deleting yours really does free the slot.

## Database tests

Some rules are checked twice, once through the API and once against the
constraint itself. An API check with no constraint behind it is only a habit.

- Two amenities with the same name, added straight to the session, make the
  commit fail.
- The same for a second review of the same place by the same person.
- After saving, `review.user_id` and `review.place_id` match the objects they
  were linked to, so the relationship and the foreign key agree.

`sql/crud_checks.sql` does the same against the hand written schema. Its last
three statements are supposed to fail:

```text
--- CONSTRAINT: a duplicate email must be rejected ---
Runtime error: UNIQUE constraint failed: users.email
--- CONSTRAINT: a second review of the same place by the same user ---
Runtime error: UNIQUE constraint failed: reviews.user_id, reviews.place_id
--- CONSTRAINT: a rating outside 1..5 must be rejected ---
Runtime error: CHECK constraint failed: rating BETWEEN 1 AND 5
```

Seeing those three errors is the pass.

## Problems found while testing

The secret key was too short. PyJWT warned on every token, because the
placeholder key was 18 bytes and HMAC-SHA256 wants at least 32. It is longer
now, and the README says plainly that it is a placeholder.

Test fixtures kept hitting the unique email rule. Several model tests built
more than one user with the same default address, and the first save failed.
The fixture numbers the addresses now. That was the constraint doing its job.

One test was checking the wrong thing. The `make_user` helper hands back the
plain password so the test can log in afterwards, so checking that the result
had no password was really checking the helper. It now checks the API's own
reply instead.

Two lines were over 79 characters. pycodestyle caught them.

## Known limits

`GET /api/v1/users/` is open to anyone and lists everybody's email. The task
does not ask for it to be locked down, so it is left as written, but on a real
site it would be an easy way to harvest addresses.

`db.create_all()` runs at startup. That is handy for SQLite in development but
it is not a proper migration setup. A real deployment would use something like
Alembic. For now `sql/schema.sql` is the reference.
