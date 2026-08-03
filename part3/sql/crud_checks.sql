-- HBnB — CRUD and constraint checks against the raw schema.
--
-- Run after schema.sql and seed.sql:
--   sqlite3 hbnb.db < sql/crud_checks.sql
--
-- Each block prints a labelled result so the output can be read top to bottom.
-- Statements that are expected to fail are marked; run them one at a time if
-- your client aborts the script on the first error.

.headers on
.mode column

SELECT '--- seed: the administrator exists and is flagged ---' AS check_name;
SELECT id, email, first_name, last_name, is_admin FROM users
WHERE email = 'admin@hbnb.io';

SELECT '--- seed: the password is stored hashed, never in clear ---'
    AS check_name;
SELECT
    substr(password, 1, 7) AS bcrypt_prefix,
    length(password)       AS digest_length,
    password <> 'admin1234' AS is_not_plaintext
FROM users WHERE email = 'admin@hbnb.io';

SELECT '--- seed: the three starter amenities are present ---' AS check_name;
SELECT id, name FROM amenities ORDER BY name;


SELECT '--- CREATE: a regular user, a place and an amenity link ---'
    AS check_name;
INSERT INTO users (id, first_name, last_name, email, password, is_admin)
VALUES ('11111111-1111-4111-8111-111111111111', 'John', 'Doe',
        'john.doe@example.com', '$2b$12$notarealhashjustforthistest', FALSE);

INSERT INTO places (id, title, description, price, latitude, longitude,
                    owner_id)
VALUES ('22222222-2222-4222-8222-222222222222', 'Cozy Apartment',
        'A nice place to stay', 100.00, 37.7749, -122.4194,
        '11111111-1111-4111-8111-111111111111');

INSERT INTO place_amenity (place_id, amenity_id)
VALUES ('22222222-2222-4222-8222-222222222222',
        '8ee76d9c-7688-4d58-a937-467ada0544dc');

SELECT p.title, u.email AS owner, a.name AS amenity
FROM places p
JOIN users u ON u.id = p.owner_id
JOIN place_amenity pa ON pa.place_id = p.id
JOIN amenities a ON a.id = pa.amenity_id;


SELECT '--- CREATE: a review by the admin on the regular user place ---'
    AS check_name;
INSERT INTO reviews (id, text, rating, user_id, place_id)
VALUES ('33333333-3333-4333-8333-333333333333', 'Great place to stay!', 5,
        '36c9050e-ddd3-4c3b-9731-9f487208bbc1',
        '22222222-2222-4222-8222-222222222222');

SELECT r.text, r.rating, u.email AS author, p.title AS place
FROM reviews r
JOIN users u ON u.id = r.user_id
JOIN places p ON p.id = r.place_id;


SELECT '--- UPDATE: reprice the place ---' AS check_name;
UPDATE places SET price = 200.00
WHERE id = '22222222-2222-4222-8222-222222222222';
SELECT title, price FROM places
WHERE id = '22222222-2222-4222-8222-222222222222';


SELECT '--- CONSTRAINT: a duplicate email must be rejected ---' AS check_name;
-- Expected: UNIQUE constraint failed: users.email
INSERT INTO users (id, first_name, last_name, email, password)
VALUES ('44444444-4444-4444-8444-444444444444', 'Impostor', 'Doe',
        'john.doe@example.com', 'x');


SELECT '--- CONSTRAINT: a second review of the same place by the same user ---'
    AS check_name;
-- Expected: UNIQUE constraint failed: reviews.user_id, reviews.place_id
INSERT INTO reviews (id, text, rating, user_id, place_id)
VALUES ('55555555-5555-4555-8555-555555555555', 'Reviewing twice', 4,
        '36c9050e-ddd3-4c3b-9731-9f487208bbc1',
        '22222222-2222-4222-8222-222222222222');


SELECT '--- CONSTRAINT: a rating outside 1..5 must be rejected ---'
    AS check_name;
-- Expected: CHECK constraint failed
INSERT INTO reviews (id, text, rating, user_id, place_id)
VALUES ('66666666-6666-4666-8666-666666666666', 'Out of range', 6,
        '11111111-1111-4111-8111-111111111111',
        '22222222-2222-4222-8222-222222222222');


SELECT '--- DELETE: removing the review leaves the place intact ---'
    AS check_name;
DELETE FROM reviews WHERE id = '33333333-3333-4333-8333-333333333333';
SELECT (SELECT COUNT(*) FROM reviews) AS reviews_left,
       (SELECT COUNT(*) FROM places)  AS places_left;
