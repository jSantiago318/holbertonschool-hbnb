# Database diagram

The tables made by [`sql/schema.sql`](../sql/schema.sql), which match the
models in [`app/models/`](../app/models/). GitHub draws the diagram below on
its own. You can also paste it into the
[Mermaid live editor](https://mermaid.live) to save it as an image.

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

## How the tables link up

| Link | Type | How it works |
| ---- | ---- | ------------ |
| User to Place | one to many | `places.owner_id` points at `users.id` |
| User to Review | one to many | `reviews.user_id` points at `users.id` |
| Place to Review | one to many | `reviews.place_id` points at `places.id` |
| Place to Amenity | many to many | the `place_amenity` table joins them |

`||--o{` means one on the left, none or many on the right. One user can own
any number of places, and every place has exactly one owner.

A place can have many amenities and an amenity can be on many places. You
cannot do that with a single column, so it is split into two one to many links
through the `place_amenity` table. That table's key is both columns together,
which stops the same amenity being added to the same place twice.

## Rules the shapes do not show

- `users.email` and `amenities.name` have to be unique.
- `reviews` has a unique rule on `user_id` and `place_id` together, so one
  person can only review a place once.
- `reviews.rating` has to be between 1 and 5.
- Every foreign key deletes on cascade. Deleting a user removes their places
  and reviews rather than leaving them pointing at nothing.

## Adding a booking table later

A booking would fit without changing anything above. It joins a guest to a
place over some dates:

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

It is the same shape as `REVIEW`. Two foreign keys, plus the extra columns the
booking itself needs. Unlike a review it has no unique rule on the pair, since
the same guest can book the same place more than once. Stopping overlapping
dates would be a job for the application, not the schema.
