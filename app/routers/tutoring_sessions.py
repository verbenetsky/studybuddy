from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/tutoring-sessions", tags=["tutoring sessions"])


def _overlaps(a_start, a_minutes, b_start, b_minutes):
    return a_start < b_start + timedelta(minutes=b_minutes) and b_start < a_start + timedelta(
        minutes=a_minutes
    )


@router.post("", response_model=schemas.TutoringSessionOut, status_code=201)
def book_session(data: schemas.TutoringSessionCreate, db: Session = Depends(get_db)):
    if data.tutor_id == data.student_id:
        raise HTTPException(422, "Tutor and student must be different users")
    for user_id in (data.tutor_id, data.student_id):
        if not db.get(models.User, user_id):
            raise HTTPException(404, f"User {user_id} not found")
    if not db.get(models.Subject, data.subject_id):
        raise HTTPException(404, "Subject not found")

    start = data.start_time.replace(tzinfo=None)
    booked = db.scalars(
        select(models.TutoringSession).where(models.TutoringSession.status == "booked")
    )
    for s in booked:
        people = {s.tutor_id, s.student_id}
        if (data.tutor_id in people or data.student_id in people) and _overlaps(
            start, data.duration_minutes, s.start_time, s.duration_minutes
        ):
            raise HTTPException(409, "Double booking: one of the users already has a session at this time")

    session = models.TutoringSession(**{**data.model_dump(), "start_time": start}, status="booked")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


@router.get("", response_model=list[schemas.TutoringSessionOut])
def list_sessions(user_id: int | None = None, db: Session = Depends(get_db)):
    query = select(models.TutoringSession)
    if user_id is not None:
        query = query.where(
            (models.TutoringSession.tutor_id == user_id)
            | (models.TutoringSession.student_id == user_id)
        )
    return db.scalars(query).all()


@router.delete("/{session_id}", status_code=204)
def cancel_session(session_id: int, db: Session = Depends(get_db)):
    session = db.get(models.TutoringSession, session_id)
    if not session:
        raise HTTPException(404, "Tutoring session not found")
    db.delete(session)
    db.commit()
    return Response(status_code=204)
