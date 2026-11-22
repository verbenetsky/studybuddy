# StudyBuddy API

**Team Syntax Error 404** · Tech for Good: API & Agile Communication

StudyBuddy is a platform where students **exchange used textbooks** and (planned) **book peer tutoring sessions**.
Textbooks are expensive, and many good books stay unused. StudyBuddy gives them a second life and helps students
save money and learn from each other.

## Team

| Name | Role |
|------|------|
| Andrii Verbenets | Project Manager / Scrum Master, Backend Lead |
| Sofiia Ruzhanska | DevOps / QA Tester |
| Sofiia Pianova | Technical Writer |

## Tech stack

- **Python 3.10+**, **FastAPI** (automatic Swagger documentation)
- **SQLAlchemy 2** with **PostgreSQL** (local SQLite file used by default)
- **pytest** for automated tests
- **Postman** for API testing

## Features (current sprint)

- Create and list users and subjects
- Offer a textbook (condition: `new`, `good`, `used`)
- Browse textbooks, filter by subject or status (`available`, `reserved`, `exchanged`)
- Reserve, update or delete a textbook
- Clear error responses: `404` (not found), `409` (conflict), `422` (invalid data)

## Getting started

```bash
git clone https://github.com/verbenetsky/studybuddy.git
cd studybuddy
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
fastapi dev app/main.py
```

- API: http://localhost:8000
- Interactive docs (Swagger): http://localhost:8000/docs

### Database

By default the app uses a local SQLite file, so it runs without setup. To use PostgreSQL:

```bash
docker compose up -d
set DATABASE_URL=postgresql+psycopg2://studybuddy:studybuddy@localhost:5432/studybuddy      # Windows
export DATABASE_URL=postgresql+psycopg2://studybuddy:studybuddy@localhost:5432/studybuddy    # Linux/macOS
fastapi dev app/main.py
```

## API endpoints

| Method | Path | Description | Success | Errors |
|--------|------|-------------|---------|--------|
| GET | `/` | Health check | 200 | |
| POST | `/users` | Create a user | 201 | 409 duplicate email, 422 |
| GET | `/users`, `/users/{id}` | List / get users | 200 | 404 |
| POST | `/subjects` | Create a subject | 201 | 409 duplicate, 422 |
| GET | `/subjects` | List subjects | 200 | |
| POST | `/textbooks` | Offer a textbook | 201 | 404 owner or subject not found, 422 |
| GET | `/textbooks` | List textbooks (`?subject_id=`, `?status=`) | 200 | 422 |
| GET | `/textbooks/{id}` | Get one textbook | 200 | 404 |
| PATCH | `/textbooks/{id}` | Update title, condition or status | 200 | 404, 409 already exchanged, 422 |
| DELETE | `/textbooks/{id}` | Remove a textbook | 204 | 404 |

### Example

```bash
curl -X POST http://localhost:8000/textbooks \
  -H "Content-Type: application/json" \
  -d '{"owner_id": 1, "subject_id": 1, "title": "Calculus, 8th ed.", "condition": "good"}'
```

Response `201 Created`:

```json
{"owner_id": 1, "subject_id": 1, "title": "Calculus, 8th ed.", "condition": "good", "id": 1, "status": "available"}
```

## Testing

**Automated tests:**

```bash
pytest
```

**Postman:** the collection is in `postman/`. Import `StudyBuddy.postman_collection.json` and
`StudyBuddy.postman_environment.json`, choose the **StudyBuddy local** environment and run the collection.
It creates a user and a subject, runs the full textbook flow (create, list, get, update, delete) and checks three error cases.

Public collection: https://www.postman.com/andrii-1297495/studybuddy/collection/ck8ap4w/studybuddy-api

## Project structure

```
app/
  main.py          FastAPI application
  database.py      database connection
  models.py        database tables
  schemas.py       request and response models
  routers/         users, subjects, textbooks
tests/             pytest tests
postman/           Postman collection and environment
docker-compose.yml PostgreSQL for local development
```

## Project status

Week 5: **code freeze**. No new features, only documentation and fixes after peer review.

**Planned next:** exchange requests, tutoring sessions (with `409` on double booking), authentication,
pagination and GitHub Actions.
