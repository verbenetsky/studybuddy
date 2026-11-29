import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)

    def override():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def ids(client):
    user = client.post("/users", json={"name": "Ola", "email": "ola@umcs.pl"}).json()
    subject = client.post("/subjects", json={"name": "Calculus"}).json()
    return {"owner_id": user["id"], "subject_id": subject["id"]}


def make_book(client, ids, **extra):
    body = {**ids, "title": "Calculus, 8th ed.", "condition": "good", **extra}
    return client.post("/textbooks", json=body)


def test_root(client):
    assert client.get("/").json() == {"message": "Hello World"}


def test_create_and_get_textbook(client, ids):
    r = make_book(client, ids)
    assert r.status_code == 201
    book = r.json()
    assert book["status"] == "available"
    assert client.get(f"/textbooks/{book['id']}").json()["title"] == "Calculus, 8th ed."
    assert len(client.get("/textbooks").json()) == 1


def test_filter_by_status(client, ids):
    book = make_book(client, ids).json()
    client.patch(f"/textbooks/{book['id']}", json={"status": "reserved"})
    assert client.get("/textbooks", params={"status": "available"}).json() == []
    assert len(client.get("/textbooks", params={"status": "reserved"}).json()) == 1


def test_update_and_delete(client, ids):
    book = make_book(client, ids).json()
    r = client.patch(f"/textbooks/{book['id']}", json={"condition": "used"})
    assert r.json()["condition"] == "used"
    assert client.delete(f"/textbooks/{book['id']}").status_code == 204
    assert client.get(f"/textbooks/{book['id']}").status_code == 404


def test_invalid_data_returns_422(client, ids):
    assert make_book(client, ids, title="").status_code == 422
    assert make_book(client, ids, condition="broken").status_code == 422


def test_unknown_owner_or_subject_returns_404(client, ids):
    assert make_book(client, ids, owner_id=999).status_code == 404
    assert make_book(client, ids, subject_id=999).status_code == 404


def test_exchanged_textbook_cannot_be_reopened(client, ids):
    book = make_book(client, ids).json()
    client.patch(f"/textbooks/{book['id']}", json={"status": "exchanged"})
    r = client.patch(f"/textbooks/{book['id']}", json={"status": "available"})
    assert r.status_code == 409


def test_duplicate_email_returns_409(client, ids):
    r = client.post("/users", json={"name": "Ola 2", "email": "ola@umcs.pl"})
    assert r.status_code == 409


# ---------- exchange requests ----------

def make_user(client, name, email):
    return client.post("/users", json={"name": name, "email": email}).json()["id"]


def test_exchange_request_accepted_marks_book_exchanged(client, ids):
    book = make_book(client, ids).json()
    buyer = make_user(client, "Ben", "ben@umcs.pl")
    other = make_user(client, "Kasia", "kasia@umcs.pl")
    r1 = client.post("/exchange-requests", json={"textbook_id": book["id"], "requester_id": buyer})
    r2 = client.post("/exchange-requests", json={"textbook_id": book["id"], "requester_id": other})
    assert r1.status_code == 201 and r1.json()["status"] == "pending"

    r = client.patch(f"/exchange-requests/{r1.json()['id']}", json={"status": "accepted"})
    assert r.status_code == 200
    assert client.get(f"/textbooks/{book['id']}").json()["status"] == "exchanged"
    reqs = {x["id"]: x["status"] for x in client.get("/exchange-requests").json()}
    assert reqs[r2.json()["id"]] == "rejected"


def test_exchange_request_conflicts(client, ids):
    book = make_book(client, ids).json()
    buyer = make_user(client, "Ben", "ben@umcs.pl")
    body = {"textbook_id": book["id"], "requester_id": buyer}
    assert client.post("/exchange-requests", json=body).status_code == 201
    assert client.post("/exchange-requests", json=body).status_code == 409  # duplicate
    own = {"textbook_id": book["id"], "requester_id": ids["owner_id"]}
    assert client.post("/exchange-requests", json=own).status_code == 409  # own book
    missing = {"textbook_id": 999, "requester_id": buyer}
    assert client.post("/exchange-requests", json=missing).status_code == 404


def test_answered_request_cannot_be_answered_again(client, ids):
    book = make_book(client, ids).json()
    buyer = make_user(client, "Ben", "ben@umcs.pl")
    req = client.post("/exchange-requests", json={"textbook_id": book["id"], "requester_id": buyer}).json()
    assert client.patch(f"/exchange-requests/{req['id']}", json={"status": "rejected"}).status_code == 200
    assert client.patch(f"/exchange-requests/{req['id']}", json={"status": "accepted"}).status_code == 409


# ---------- tutoring sessions ----------

def session_body(ids, tutor, start="2026-12-01T10:00:00", minutes=60):
    return {"tutor_id": tutor, "student_id": ids["owner_id"], "subject_id": ids["subject_id"],
            "start_time": start, "duration_minutes": minutes}


def test_book_and_cancel_session(client, ids):
    tutor = make_user(client, "Tom", "tom@umcs.pl")
    r = client.post("/tutoring-sessions", json=session_body(ids, tutor))
    assert r.status_code == 201 and r.json()["status"] == "booked"
    assert len(client.get("/tutoring-sessions", params={"user_id": tutor}).json()) == 1
    assert client.delete(f"/tutoring-sessions/{r.json()['id']}").status_code == 204


def test_double_booking_returns_409(client, ids):
    tutor = make_user(client, "Tom", "tom@umcs.pl")
    assert client.post("/tutoring-sessions", json=session_body(ids, tutor)).status_code == 201
    overlap = session_body(ids, tutor, start="2026-12-01T10:30:00")
    assert client.post("/tutoring-sessions", json=overlap).status_code == 409
    later = session_body(ids, tutor, start="2026-12-01T11:00:00")
    assert client.post("/tutoring-sessions", json=later).status_code == 201


def test_session_validation(client, ids):
    same = session_body(ids, ids["owner_id"])
    assert client.post("/tutoring-sessions", json=same).status_code == 422
    tutor = make_user(client, "Tom", "tom@umcs.pl")
    assert client.post("/tutoring-sessions", json=session_body(ids, tutor, minutes=5)).status_code == 422
    assert client.post("/tutoring-sessions", json=session_body(ids, 999)).status_code == 404
