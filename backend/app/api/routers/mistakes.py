from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.dependencies import require_same_origin, require_session
from app.schemas.mistakes import Mistake, MistakeInput, MistakeSummary
from app.services import mistakes

router = APIRouter(prefix="/api/mistakes")
Owner = Annotated[int, Depends(require_session)]
MUTATION = [Depends(require_same_origin)]


@router.get("", response_model=list[MistakeSummary])
def list_mistakes(owner: Owner, grade_number: int, subject_code: str) -> list[MistakeSummary]:
    return mistakes.list_active(owner, grade_number, subject_code)


@router.get("/recycle-bin", response_model=list[MistakeSummary])
def list_recycled(owner: Owner) -> list[MistakeSummary]:
    return mistakes.list_recycled(owner)


@router.get("/{mistake_id}", response_model=Mistake)
def get_mistake(mistake_id: int, owner: Owner) -> Mistake:
    try:
        return mistakes.get(owner, mistake_id)
    except mistakes.MistakeNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mistake not found") from exc


@router.post("", response_model=Mistake, status_code=201, dependencies=MUTATION)
def create_mistake(data: MistakeInput, owner: Owner) -> Mistake:
    try:
        return mistakes.create(owner, data)
    except mistakes.InvalidClassificationError as exc:
        raise HTTPException(status_code=422, detail="Invalid grade and subject") from exc


@router.put("/{mistake_id}", response_model=Mistake, dependencies=MUTATION)
def update_mistake(mistake_id: int, data: MistakeInput, owner: Owner) -> Mistake:
    try:
        return mistakes.update(owner, mistake_id, data)
    except mistakes.MistakeNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mistake not found") from exc
    except mistakes.InvalidClassificationError as exc:
        raise HTTPException(status_code=422, detail="Invalid grade and subject") from exc


@router.post("/{mistake_id}/recycle", status_code=204, dependencies=MUTATION)
def recycle_mistake(mistake_id: int, owner: Owner) -> Response:
    try:
        mistakes.recycle(owner, mistake_id)
    except mistakes.MistakeNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mistake not found") from exc
    return Response(status_code=204)


@router.post("/{mistake_id}/restore", status_code=204, dependencies=MUTATION)
def restore_mistake(mistake_id: int, owner: Owner) -> Response:
    try:
        mistakes.restore(owner, mistake_id)
    except mistakes.MistakeNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mistake not found") from exc
    return Response(status_code=204)


@router.post("/{mistake_id}/permanent-delete", status_code=204, dependencies=MUTATION)
def permanently_delete_mistake(mistake_id: int, owner: Owner) -> Response:
    try:
        mistakes.permanently_delete(owner, mistake_id)
    except mistakes.MistakeNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Mistake not found") from exc
    return Response(status_code=204)
