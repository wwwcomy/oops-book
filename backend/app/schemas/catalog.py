from pydantic import BaseModel


class Grade(BaseModel):
    number: int
    subjects: list[str]


class Catalog(BaseModel):
    grades: list[Grade]
