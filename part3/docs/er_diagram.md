# HBnB — database schema

Entity-relationship diagram of the schema created by
[`sql/schema.sql`](../sql/schema.sql) and mapped by the SQLAlchemy models in
[`app/models/`](../app/models/). GitHub renders the Mermaid block below
directly; it can also be pasted into the
[Mermaid Live Editor](https://mermaid.live) to export a PNG or SVG.

```mermaid
erDiagram
    USER {
        char(36)     id PK
        varchar(255) first_name
        varchar(255) last_name
        varchar(255) email UK
        varchar(255) password
        boolean      is_admin
        datetime     created_at
        datetime     updated_at
    }

    PLACE {
        char(36)       id PK
        varchar(255)   title
        text           description
        decimal(10-2)  price
        float          latitude
        float          longitude
        char(36)       owner_id FK
        datetime       created_at
        datetime       updated_at
    }

    REVIEW {
        char(36) id PK
        text     text
        int      rating
        char(36) user_id FK
        char(36) place_id FK
        datetime created_at
        datetime updated_at
    }

    AMENITY {
        char(36)     id PK
        varchar(255) name UK
        datetime     created_at
        datetime     updated_at
    }

    PLACE_AMENITY {
        char(36) place_id PK, FK
        char(36) amenity_id PK, FK
    }

    USER  ||--o{ PLACE         : owns
    USER  ||--o{ REVIEW        : writes
    PLACE ||--o{ REVIEW        : receives
    PLACE ||--o{ PLACE_AMENITY : offers
    AMENITY ||--o{ PLACE_AMENITY : "is offered at"
```

## Reading the relationships

| Relationship | Cardinality | How it is carried |
|--------------|-------------|-------------------|
| User → Place | one-to-many | `places.owner_id` references `users.id` |
| User → Review | one-to-many | `reviews.user_id` references `users.id` |
| Place → Review | one-to-many | `reviews.place_id` references `places.id` |
| Place ↔ Amenity | many-to-many | `place_amenity` join table, composite PK |

`||--o{` reads as "exactly one on the left, zero or more on the right": one
user owns any number of places, and every place has exactly one owner.

The many-to-many between `PLACE` and `AMENITY` cannot be expressed with a
single foreign key, so it is split into two one-to-many relationships through
`PLACE_AMENITY`. Its composite primary key `(place_id, amenity_id)` is what
stops the same amenity being attached to the same place twice.

## Constraints not visible in the shape

- `users.email` and `amenities.name` are `UNIQUE`.
- `reviews` carries `UNIQUE (user_id, place_id)` — a user may review a given
  place only once. The API checks this first so the client gets a readable
  error, but the constraint is what actually guarantees it.
- `reviews.rating` carries `CHECK (rating BETWEEN 1 AND 5)`.
- Every foreign key is `ON DELETE CASCADE`: deleting a user removes the places
  and reviews that would otherwise be orphaned.

## Extending the model

A booking system is the natural next entity, and it fits without disturbing
anything above — a `RESERVATION` joins a guest to a place over a date range:

```mermaid
erDiagram
    USER {
        char(36) id PK
    }
    PLACE {
        char(36) id PK
    }
    RESERVATION {
        char(36)       id PK
        char(36)       user_id FK
        char(36)       place_id FK
        date           check_in
        date           check_out
        decimal(10-2)  total_price
        varchar(20)    status
    }

    USER  ||--o{ RESERVATION : books
    PLACE ||--o{ RESERVATION : "is booked as"
```

It is the same shape as `REVIEW`: two foreign keys turning what looks like a
many-to-many between users and places into two one-to-many relationships, with
the extra columns the association itself needs. Unlike `REVIEW` it carries no
unique constraint on `(user_id, place_id)` — the same guest may book the same
place many times, just not for overlapping dates, which is a rule for the
application rather than the schema.
