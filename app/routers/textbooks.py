from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/textbooks", tags=["textbooks"])


@router.post("", response_model=schemas.TextbookOut, status_code=201)
def create_textbook(data: schemas.TextbookCreate, db: Session = Depends(get_db)):
    if not db.get(models.User, data.owner_id):
        raise HTTPException(404, "Owner not found")
    if not db.get(models.Subject, data.subject_id):
        raise HTTPException(404, "Subject not found")
    book = models.Textbook(**data.model_dump(), status="available")
    db.add(book)
    db.commit()
    db.refresh(book)
    return book


@router.get("", response_model=list[schemas.TextbookOut])
def list_textbooks(
    subject_id: int | None = None,
    status: schemas.Status | None = None,
    db: Session = Depends(get_db),
):
    query = select(models.Textbook)
    if subject_id is not None:
        query = query.where(models.Textbook.subject_id == subject_id)
    if status is not None:
        query = query.where(models.Textbook.status == status)
    return db.scalars(query).all()


@router.get("/{textbook_id}", response_model=schemas.TextbookOut)
def get_textbook(textbook_id: int, db: Session = Depends(get_db)):
    book = db.get(models.Textbook, textbook_id)
    if not book:
        raise HTTPException(404, "Textbook not found")
    return book


@router.patch("/{textbook_id}", response_model=schemas.TextbookOut)
def update_textbook(
    textbook_id: int, data: schemas.TextbookUpdate, db: Session = Depends(get_db)
):
    book = db.get(models.Textbook, textbook_id)
    if not book:
        raise HTTPException(404, "Textbook not found")
    if book.status == "exchanged" and data.status and data.status != "exchanged":
        raise HTTPException(409, "This textbook has already been exchanged")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(book, field, value)
    db.commit()
    db.refresh(book)
    return book


@router.delete("/{textbook_id}", status_code=204)
def delete_textbook(textbook_id: int, db: Session = Depends(get_db)):
    book = db.get(models.Textbook, textbook_id)
    if not book:
        raise HTTPException(404, "Textbook not found")
    db.delete(book)
    db.commit()
    return Response(status_code=204)
