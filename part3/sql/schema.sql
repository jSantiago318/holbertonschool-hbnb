-- HBnB — database schema.
--
-- Written by hand rather than generated from the ORM, so the constraints the
-- application relies on are visible in one place. It matches the SQLAlchemy
-- models in app/models/ exactly.
--
--   sqlite3 hbnb.db < sql/schema.sql
--   mysql -u <user> -p <database> < sql/schema.sql
--
-- Dropped in reverse dependency order so the foreign keys never block it.
DROP TABLE IF EXISTS place_amenity;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS places;
DROP TABLE IF EXISTS amenities;
DROP TABLE IF EXISTS users;


-- Ids are UUID4 strings rather than auto-increment integers: they can be
-- generated anywhere without coordination, and they leak neither the number of
-- rows nor the order they were created in.
CREATE TABLE users (
    id          CHAR(36)     PRIMARY KEY,
    first_name  VARCHAR(255) NOT NULL,
    last_name   VARCHAR(255) NOT NULL,
    email       VARCHAR(255) NOT NULL UNIQUE,
    password    VARCHAR(255) NOT NULL,
    is_admin    BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at  DATETIME,
    updated_at  DATETIME
);


CREATE TABLE amenities (
    id          CHAR(36)     PRIMARY KEY,
    name        VARCHAR(255) NOT NULL UNIQUE,
    created_at  DATETIME,
    updated_at  DATETIME
);


CREATE TABLE places (
    id          CHAR(36)       PRIMARY KEY,
    title       VARCHAR(255)   NOT NULL,
    description TEXT,
    price       DECIMAL(10, 2) NOT NULL,
    latitude    FLOAT          NOT NULL,
    longitude   FLOAT          NOT NULL,
    owner_id    CHAR(36)       NOT NULL,
    created_at  DATETIME,
    updated_at  DATETIME,
    CONSTRAINT fk_places_owner
        FOREIGN KEY (owner_id) REFERENCES users (id)
        ON DELETE CASCADE
);


CREATE TABLE reviews (
    id          CHAR(36) PRIMARY KEY,
    text        TEXT     NOT NULL,
    rating      INT      NOT NULL CHECK (rating BETWEEN 1 AND 5),
    user_id     CHAR(36) NOT NULL,
    place_id    CHAR(36) NOT NULL,
    created_at  DATETIME,
    updated_at  DATETIME,
    CONSTRAINT fk_reviews_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_reviews_place
        FOREIGN KEY (place_id) REFERENCES places (id)
        ON DELETE CASCADE,
    -- One review per place per user. The API checks this too, but the
    -- constraint is what actually guarantees it.
    CONSTRAINT unique_user_place UNIQUE (user_id, place_id)
);


-- Many-to-many between places and amenities. The composite primary key stops
-- the same pair being recorded twice.
CREATE TABLE place_amenity (
    place_id    CHAR(36) NOT NULL,
    amenity_id  CHAR(36) NOT NULL,
    PRIMARY KEY (place_id, amenity_id),
    CONSTRAINT fk_place_amenity_place
        FOREIGN KEY (place_id) REFERENCES places (id)
        ON DELETE CASCADE,
    CONSTRAINT fk_place_amenity_amenity
        FOREIGN KEY (amenity_id) REFERENCES amenities (id)
        ON DELETE CASCADE
);
