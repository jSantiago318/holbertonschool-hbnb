# Task 0 — High-Level Package Diagram

## Diagram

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

## Notes

- **Presentation** — API endpoints + services. Receives requests, returns
  responses. No business rules.
- **Business Logic** — models (`User`, `Place`, `Review`, `Amenity`) + `HBnBFacade`.
  Holds all business rules.
- **Persistence** — repositories + database. Only layer that touches storage.

**Facade pattern:** Presentation calls one object (`HBnBFacade`) instead of
reaching into many models/repos. → decoupling, single coordination point, thin
API. Applies Dependency Inversion + Single Responsibility.
