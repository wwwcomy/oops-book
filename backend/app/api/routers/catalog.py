from fastapi import APIRouter, Depends

from app.api.dependencies import require_session
from app.models.catalog import CatalogData
from app.schemas.catalog import Catalog
from app.services.catalog import read_catalog

router = APIRouter()


@router.get("/api/catalog", dependencies=[Depends(require_session)], response_model=Catalog)
def catalog() -> CatalogData:
    return read_catalog()
