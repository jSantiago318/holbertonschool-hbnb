# HBnB Evolution — Part 1: Technical Documentation

Technical blueprint for **HBnB Evolution**, a simplified AirBnB-like app.

## 📄 Main deliverable

**[HBnB_Technical_Documentation.md](HBnB_Technical_Documentation.md)** — the
complete compiled technical document (all diagrams + explanatory notes in one
place). Start here.

## Contents

| # | Deliverable | File |
|---|-------------|------|
| — | **Compiled technical document** | [HBnB_Technical_Documentation.md](HBnB_Technical_Documentation.md) |
| 0 | High-Level Package Diagram | [diagrams/01_package_diagram.md](diagrams/01_package_diagram.md) |
| 1 | Detailed Class Diagram (Business Logic) | [diagrams/02_class_diagram.md](diagrams/02_class_diagram.md) |
| 2 | Sequence Diagrams (API calls) | [diagrams/03_sequence_diagrams.md](diagrams/03_sequence_diagrams.md) |

Diagrams use **Mermaid.js** (render on GitHub, version-controlled).

## Architecture

Three-layer architecture, top-down via the **Facade Pattern**:

| Layer | Responsibility |
|-------|----------------|
| Presentation | API endpoints / services |
| Business Logic | Models + `HBnBFacade`; all business rules |
| Persistence | Repositories + database |

## Entities

Four entities (`User`, `Place`, `Review`, `Amenity`), all inheriting `id`
(UUID4) + `created_at`/`updated_at` from an abstract `BaseModel`.

- User owns many Places, writes many Reviews
- Place has many Reviews (composition) + many Amenities (aggregation, many-to-many)

## Documented API calls

1. User registration — `POST /users`
2. Place creation — `POST /places`
3. Review submission — `POST /places/{id}/reviews`
4. List places — `GET /places`

## SOLID

SRP (one concern per layer/class) · OCP (extend `BaseModel`) · LSP (subclasses
substitute for `BaseModel`) · ISP (focused facade ops) · DIP (Presentation
depends on the facade abstraction).

## Business rules

- **User** — first/last name, email, password, `is_admin`; register/update/delete.
- **Place** — title, description, price, lat, lon; owned by a User; has amenities; CRUD + list.
- **Review** — one place + one user; rating + comment; CRUD + list by place.
- **Amenity** — name, description; CRUD + list.
- **All** — unique `id`; `created_at` / `updated_at`.
