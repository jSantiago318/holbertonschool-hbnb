# Task 1 — Detailed Class Diagram (Business Logic Layer)

## Diagram

```mermaid
classDiagram
    class BaseModel {
        <<abstract>>
        +UUID4 id
        +datetime created_at
        +datetime updated_at
        +save() void
        +update(data: dict) void
        +to_dict() dict
    }
    class User {
        +str first_name
        +str last_name
        +str email
        -str password
        +bool is_admin
        +register() User
        +update_profile(data: dict) void
        +delete() void
    }
    class Place {
        +str title
        +str description
        +float price
        +float latitude
        +float longitude
        +User owner
        +create() Place
        +update(data: dict) void
        +delete() void
        +add_amenity(amenity: Amenity) void
        +list_amenities() List~Amenity~
    }
    class Review {
        +int rating
        +str comment
        +Place place
        +User author
        +create() Review
        +update(data: dict) void
        +delete() void
    }
    class Amenity {
        +str name
        +str description
        +create() Amenity
        +update(data: dict) void
        +delete() void
    }

    BaseModel <|-- User
    BaseModel <|-- Place
    BaseModel <|-- Review
    BaseModel <|-- Amenity

    User "1" --> "0..*" Place : owns
    User "1" --> "0..*" Review : writes
    Place "1" *-- "0..*" Review : composition
    Place "0..*" o-- "0..*" Amenity : aggregation
```

## Notes

**Notation:** `<|--` inheritance · `-->` association · `*--` composition
(part dies with whole) · `o--` aggregation (part is shared/independent) ·
`"1"`/`"0..*"` multiplicity.

**Entities**
- **BaseModel** (abstract) — shared `id` (UUID4) + audit timestamps + `save`/
  `update`/`to_dict`. All entities inherit it (DRY, Open–Closed).
- **User** — name, email, private `password`, `is_admin` flag. CRUD on profile.
- **Place** — title, description, price, lat/lon, `owner`. CRUD + amenity mgmt.
- **Review** — rating, comment, refs to `place` + `author`. CRUD.
- **Amenity** — name, description. CRUD.

**Relationships**
- `User → Place` (owns) and `User → Review` (writes): associations, independent
  lifecycles.
- `Place *-- Review`: composition — delete place → reviews gone.
- `Place o-- Amenity`: aggregation, many-to-many — amenities outlive any place.

**SOLID:** SRP (one entity per class) · OCP (extend `BaseModel`) · LSP (subclass
substitutes for `BaseModel`) · ISP (each entity exposes only its own methods) ·
DIP (other layers depend on these models, not vice versa).
