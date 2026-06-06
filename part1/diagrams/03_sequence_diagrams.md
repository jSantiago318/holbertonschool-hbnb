# Task 2 — Sequence Diagrams for API Calls

Flow in every call: **API (Presentation) → Facade + Models (Business Logic) → Repository/DB (Persistence)**.

---

## 1. User Registration — `POST /api/v1/users`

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

Email already taken → facade raises error → `409 Conflict`.

---

## 2. Place Creation — `POST /api/v1/places`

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

---

## 3. Review Submission — `POST /api/v1/places/{id}/reviews`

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

---

## 4. List Places — `GET /api/v1/places`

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

---

## Notes

- API only validates request shape + serializes the response.
- Facade orchestrates: loads entities, builds/validates the model, calls the repo.
- Repository is the only component that talks to the database.
