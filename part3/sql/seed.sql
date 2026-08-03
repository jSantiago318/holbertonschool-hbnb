-- HBnB — initial data.
--
-- Run after sql/schema.sql:
--   sqlite3 hbnb.db < sql/seed.sql
--
-- This script is how the system bootstraps. Creating a user through the API
-- requires an administrator token, and a token requires an existing
-- administrator — so the first one has to be inserted directly.

-- Administrator.
--
-- The id is fixed by the project brief. The password is the bcrypt digest of
-- `admin1234`, generated with cost 12:
--
--   python -c "import bcrypt; \
--       print(bcrypt.hashpw(b'admin1234', bcrypt.gensalt(12)).decode())"
--
-- Re-running that command yields a different string — bcrypt salts every hash
-- — and any of them is equally valid.
INSERT INTO users (id, first_name, last_name, email, password, is_admin)
VALUES (
    '36c9050e-ddd3-4c3b-9731-9f487208bbc1',
    'Admin',
    'HBnB',
    'admin@hbnb.io',
    '$2b$12$XT.fLtUrBmJiu20XocM2zeTyFEOKbTRcaTb7DYnBuTQdEvsXlWvmm',
    TRUE
);


-- Starter amenities, with UUID4 ids generated once and fixed here so the
-- script is reproducible.
INSERT INTO amenities (id, name) VALUES
    ('8ee76d9c-7688-4d58-a937-467ada0544dc', 'WiFi'),
    ('4d01f4de-1b80-42e9-b176-9825eb8cd5c1', 'Swimming Pool'),
    ('3e64d727-248a-4045-bfbe-44fd3da4e0f8', 'Air Conditioning');
