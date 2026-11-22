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
