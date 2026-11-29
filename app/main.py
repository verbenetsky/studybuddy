from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import models  # noqa: F401  (registers tables)
from .database import Base, engine
from .routers import exchange_requests, subjects, textbooks, tutoring_sessions, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="StudyBuddy API",
    description="Students exchange used textbooks and book peer tutoring.",
    version="0.3.0",
    lifespan=lifespan,
)

app.include_router(users.router)
app.include_router(subjects.router)
app.include_router(textbooks.router)
app.include_router(exchange_requests.router)
app.include_router(tutoring_sessions.router)


@app.get("/", tags=["health"])
def root():
    return {"message": "Hello World"}
