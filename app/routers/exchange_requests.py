from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/exchange-requests", tags=["exchange requests"])


@router.post("", response_model=schemas.ExchangeRequestOut, status_code=201)
def create_request(data: schemas.ExchangeRequestCreate, db: Session = Depends(get_db)):
    book = db.get(models.Textbook, data.textbook_id)
    if not book:
        raise HTTPException(404, "Textbook not found")
    if not db.get(models.User, data.requester_id):
        raise HTTPException(404, "Requester not found")
    if book.owner_id == data.requester_id:
        raise HTTPException(409, "You cannot request your own textbook")
    if book.status != "available":
        raise HTTPException(409, "This textbook is not available")
    duplicate = db.scalar(
        select(models.ExchangeRequest).where(
            models.ExchangeRequest.textbook_id == data.textbook_id,
            models.ExchangeRequest.requester_id == data.requester_id,
            models.ExchangeRequest.status == "pending",
        )
    )
    if duplicate:
        raise HTTPException(409, "You have already requested this textbook")
    request = models.ExchangeRequest(**data.model_dump(), status="pending")
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


@router.get("", response_model=list[schemas.ExchangeRequestOut])
def list_requests(textbook_id: int | None = None, db: Session = Depends(get_db)):
    query = select(models.ExchangeRequest)
    if textbook_id is not None:
        query = query.where(models.ExchangeRequest.textbook_id == textbook_id)
    return db.scalars(query).all()


@router.patch("/{request_id}", response_model=schemas.ExchangeRequestOut)
def answer_request(
    request_id: int, data: schemas.ExchangeRequestUpdate, db: Session = Depends(get_db)
):
    request = db.get(models.ExchangeRequest, request_id)
    if not request:
        raise HTTPException(404, "Exchange request not found")
    if request.status != "pending":
        raise HTTPException(409, "This request has already been answered")
    book = db.get(models.Textbook, request.textbook_id)
    if data.status == "accepted":
        if book.status == "exchanged":
            raise HTTPException(409, "This textbook has already been exchanged")
        book.status = "exchanged"
        # every other pending request for this book is rejected
        others = db.scalars(
            select(models.ExchangeRequest).where(
                models.ExchangeRequest.textbook_id == book.id,
                models.ExchangeRequest.id != request.id,
                models.ExchangeRequest.status == "pending",
            )
        )
        for other in others:
            other.status = "rejected"
    request.status = data.status
    db.commit()
    db.refresh(request)
    return request
