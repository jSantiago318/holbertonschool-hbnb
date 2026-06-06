# HBnB Evolution — Technical Documentation

**Part 1 — Architecture & Design Blueprint**

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Business Logic Layer](#3-business-logic-layer)
4. [API Interaction Flow](#4-api-interaction-flow)
5. [Design Principles (SOLID)](#5-design-principles-solid)

---

## 1. Introduction

### Purpose
This document is the technical blueprint for **HBnB Evolution**, a simplified
AirBnB-like application. It compiles the architecture diagram, the business-logic
class design, and the API interaction flows into one reference used to guide the
implementation phases (Parts 2 and 3).

### Scope
HBnB supports four areas of functionality:

- **User Management** — register, update profile, delete; regular vs. admin users.
- **Place Management** — list properties with details and amenities.
- **Review Management** — leave ratings and comments on visited places.
- **Amenity Management** — manage amenities attached to places.

### How to read this document
Each section presents a UML diagram (Mermaid.js) followed by explanatory notes
covering the diagram's purpose, its key components, and the design decisions
behind it.

---

## 2. High-Level Architecture

### Purpose
Show the overall structure: a three-layer architecture in which each layer talks
to the next through a single facade.

### Diagram — Package Diagram

```mermaid
classDiagram
    class PresentationLayer {
        <<Layer>>
        +UserAPI
        +PlaceAPI
        +ReviewAPI
        +AmenityAPI
        +Services
    }
    class BusinessLogicLayer {
        <<Layer>>
        +HBnBFacade
        +User
        +Place
        +Review
        +Amenity
    }
    class PersistenceLayer {
        <<Layer>>
        +UserRepository
        +PlaceRepository
        +ReviewRepository
        +AmenityRepository
        +Database
    }
    PresentationLayer --> BusinessLogicLayer : uses Facade Pattern
    BusinessLogicLayer --> PersistenceLayer : Repository / DB Operations
```

### Notes

**The three layers**
- **Presentation** — API endpoints + services. Receives requests, returns
  responses. Contains no business rules.
- **Business Logic** — domain models (`User`, `Place`, `Review`, `Amenity`) plus
  the `HBnBFacade`. Holds all business rules and validation.
- **Persistence** — repositories + database. The only layer that reads/writes
  storage.

**Facade pattern (design decision)**
The Presentation layer calls a single object, `HBnBFacade`, instead of reaching
into individual models or repositories. This decouples the API from the internal
structure of the business logic, gives a single point to coordinate operations
that touch several entities, and keeps the API code thin. It is a direct
application of the Dependency Inversion and Single Responsibility principles.

**Data flow** is strictly top-down: Presentation → Business Logic → Persistence.
The API never touches the database directly.

---

## 3. Business Logic Layer

### Purpose
Define the core entities, their attributes and methods, and the relationships
between them.

### Diagram — Class Diagram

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

### Notes

**Notation:** `<\|--` inheritance · `-->` association · `*--` composition (part
dies with the whole) · `o--` aggregation (part is shared and independent) ·
`"1"` / `"0..*"` multiplicity.

**Entities**
- **BaseModel** (abstract) — supplies the shared `id` (UUID4) and audit
  timestamps (`created_at`, `updated_at`) plus `save`/`update`/`to_dict`. Every
  entity inherits it, so audit identity is defined once (DRY, Open–Closed).
- **User** — first/last name, email, private `password`, and an `is_admin` flag
  distinguishing administrators. Methods cover profile CRUD.
- **Place** — title, description, price, latitude, longitude, and an `owner`
  reference. Methods cover CRUD plus amenity management.
- **Review** — rating, comment, and references to its `place` and `author`. CRUD.
- **Amenity** — name and description. CRUD.

**Relationships (design decisions)**
- **User → Place (owns)** and **User → Review (writes)** are plain associations:
  the entities have independent lifecycles.
- **Place *-- Review (composition):** a review cannot exist without its place;
  deleting the place deletes its reviews.
- **Place o-- Amenity (aggregation, many-to-many):** a place offers many
  amenities and an amenity belongs to many places, but amenities exist
  independently of any single place.

---

## 4. API Interaction Flow

### Purpose
Show how a request travels through the layers for four representative API calls.
In every case: **API (Presentation) → Facade + Models (Business Logic) →
Repository/DB (Persistence)**.

### 4.1 User Registration — `POST /api/v1/users`

```mermaid
sequenceDiagram
    actor Client
    participant API as UserAPI
    participant Facade as HBnBFacade
    participant User as User Model
    participant Repo as UserRepository

    Client->>API: POST /users {first_name, last_name, email, password}
    API->>Facade: create_user(data)
    Facade->>Repo: get_by_email(email)
    Repo-->>Facade: None
    Facade->>User: new User(data) + validate
    User-->>Facade: user
    Facade->>Repo: add(user)
    Repo-->>Facade: saved user
    Facade-->>API: user
    API-->>Client: 201 Created
```

*If the email is already taken, the facade raises an error and the API returns
`409 Conflict`.*

### 4.2 Place Creation — `POST /api/v1/places`

```mermaid
sequenceDiagram
    actor Client
    participant API as PlaceAPI
    participant Facade as HBnBFacade
    participant Place as Place Model
    participant Repo as PlaceRepository

    Client->>API: POST /places {title, price, lat, lon, owner_id}
    API->>Facade: create_place(data)
    Facade->>Repo: get_user(owner_id)
    Repo-->>Facade: owner
    Facade->>Place: new Place(data, owner) + validate
    Place-->>Facade: place
    Facade->>Repo: add(place)
    Repo-->>Facade: saved place
    Facade-->>API: place
    API-->>Client: 201 Created
```

### 4.3 Review Submission — `POST /api/v1/places/{id}/reviews`

```mermaid
sequenceDiagram
    actor Client
    participant API as ReviewAPI
    participant Facade as HBnBFacade
    participant Review as Review Model
    participant Repo as ReviewRepository

    Client->>API: POST /places/{id}/reviews {rating, comment, user_id}
    API->>Facade: create_review(place_id, data)
    Facade->>Repo: get_place(place_id) + get_user(user_id)
    Repo-->>Facade: place, user
    Facade->>Review: new Review(...) + validate rating
    Review-->>Facade: review
    Facade->>Repo: add(review)
    Repo-->>Facade: saved review
    Facade-->>API: review
    API-->>Client: 201 Created
```

### 4.4 List Places — `GET /api/v1/places`

```mermaid
sequenceDiagram
    actor Client
    participant API as PlaceAPI
    participant Facade as HBnBFacade
    participant Repo as PlaceRepository

    Client->>API: GET /places?price_max=100
    API->>Facade: get_places(filters)
    Facade->>Repo: list(filters)
    Repo-->>Facade: [place, ...]
    Facade-->>API: places
    API-->>Client: 200 OK [ ... ]
```

### Notes
- The **API** only validates the request shape and serializes the response.
- The **Facade** orchestrates: it loads any entities it needs, builds and
  validates the model, then calls the repository.
- The **Repository** is the only component that talks to the database.

---

## 5. Design Principles (SOLID)

The design follows the SOLID principles throughout:

- **Single Responsibility** — each layer, and each entity class, has one reason
  to change.
- **Open–Closed** — new entities extend `BaseModel` without modifying it.
- **Liskov Substitution** — any `BaseModel` subclass can stand in for the base
  via the shared `save()` / `to_dict()` contract.
- **Interface Segregation** — entities expose only the methods relevant to them.
- **Dependency Inversion** — the Presentation layer depends on the `HBnBFacade`
  abstraction, not on concrete models or the database.

---

## Business Rules Reference

- **User** — first name, last name, email, password; `is_admin` boolean;
  register, update, delete.
- **Place** — title, description, price, latitude, longitude; owned by a User;
  has a list of amenities; create, update, delete, list.
- **Review** — associated with one place and one user; rating and comment;
  create, update, delete, list by place.
- **Amenity** — name and description; create, update, delete, list.
- **All entities** — unique `id` (UUID4); `created_at` and `updated_at`
  timestamps for audit.
