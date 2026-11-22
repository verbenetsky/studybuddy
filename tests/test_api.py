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
