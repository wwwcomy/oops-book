from itertools import groupby

from app.models.catalog import CatalogData, GradeCatalog
from app.repositories import catalog
from app.repositories.database import transaction


def read_catalog() -> CatalogData:
    with transaction() as connection:
        rows = catalog.grade_subjects(connection)
    return {
        "grades": [
            GradeCatalog(number=number, subjects=[subject for _, subject in items])
            for number, items in groupby(rows, key=lambda row: row[0])
        ]
    }
