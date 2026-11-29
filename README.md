# StudyBuddy API

**Team Syntax Error 404** · Tech for Good: API & Agile Communication

StudyBuddy is a platform where students **exchange used textbooks** and **book peer tutoring sessions**.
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

## Features

- Create and list users and subjects
- Offer a textbook (condition: `new`, `good`, `used`)
- Browse textbooks, filter by subject or status (`available`, `reserved`, `exchanged`)
- Reserve, update or delete a textbook
- Send an exchange request for a textbook; the owner accepts or rejects it
  (accepting marks the book as `exchanged` and rejects all other pending requests)
- Book and cancel peer tutoring sessions, with **double-booking protection**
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
| POST | `/exchange-requests` | Request a textbook | 201 | 404, 409 own book / not available / duplicate request, 422 |
| GET | `/exchange-requests` | List requests (`?textbook_id=`) | 200 | |
| PATCH | `/exchange-requests/{id}` | Accept or reject a request | 200 | 404, 409 already answered or book exchanged, 422 |
| POST | `/tutoring-sessions` | Book a tutoring session | 201 | 404, 409 double booking, 422 |
| GET | `/tutoring-sessions` | List sessions (`?user_id=`) | 200 | |
| DELETE | `/tutoring-sessions/{id}` | Cancel a session | 204 | 404 |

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

**Automated tests** (14 tests, also run by GitHub Actions on every push):

```bash
pytest
```

**Postman:** the collection is in `postman/`. Import `StudyBuddy.postman_collection.json` and
`StudyBuddy.postman_environment.json`, choose the **StudyBuddy local** environment and run the collection.
It runs 20 requests: the full textbook flow, an exchange request that is accepted, a tutoring session,
and error cases (404, 409 duplicate email, 409 double booking, 422).

Public collection: https://www.postman.com/andrii-1297495/studybuddy/collection/ck8ap4w/studybuddy-api

## Project structure

```
app/
  main.py          FastAPI application
  database.py      database connection
  models.py        database tables
  schemas.py       request and response models
  routers/         users, subjects, textbooks, exchange_requests, tutoring_sessions
tests/             pytest tests
postman/           Postman collection and environment
docker-compose.yml PostgreSQL for local development
.github/workflows/ GitHub Actions: runs the tests on every push
```

## Project status

All planned core features are implemented: textbooks, exchange requests and tutoring sessions,
with automated tests and a Postman collection.

**Planned next:** authentication (only the owner can change a textbook), pagination and notifications.
