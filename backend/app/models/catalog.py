from typing import TypedDict


class GradeCatalog(TypedDict):
    number: int
    subjects: list[str]


class CatalogData(TypedDict):
    grades: list[GradeCatalog]
