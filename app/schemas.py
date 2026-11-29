from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Condition = Literal["new", "good", "used"]
Status = Literal["available", "reserved", "exchanged"]


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    university: str = ""
    role: Literal["student", "tutor"] = "student"


class UserOut(UserCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SubjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class SubjectOut(SubjectCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int


class TextbookCreate(BaseModel):
    owner_id: int
    subject_id: int
    title: str = Field(min_length=1, max_length=200)
    condition: Condition


class TextbookUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    condition: Condition | None = None
    status: Status | None = None


class TextbookOut(TextbookCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: Status


class ExchangeRequestCreate(BaseModel):
    textbook_id: int
    requester_id: int


class ExchangeRequestUpdate(BaseModel):
    status: Literal["accepted", "rejected"]


class ExchangeRequestOut(ExchangeRequestCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: Literal["pending", "accepted", "rejected"]


class TutoringSessionCreate(BaseModel):
    tutor_id: int
    student_id: int
    subject_id: int
    start_time: datetime
    duration_minutes: int = Field(default=60, ge=15, le=240)


class TutoringSessionOut(TutoringSessionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: str
