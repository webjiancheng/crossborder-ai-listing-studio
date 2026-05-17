from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.light_mutation import (
    GenerateSelectedMutationsResponse,
    MutationGenerationPreviewResponse,
    MutationCandidateResponse,
)
from app.services.light_mutation_service import LightMutationService

router = APIRouter(tags=["light-mutation"])
service = LightMutationService()


@router.post(
    "/api/products/{raw_product_id}/mutation-candidates",
    response_model=list[MutationCandidateResponse],
    status_code=status.HTTP_201_CREATED,
)
def create_mutation_candidates(
    raw_product_id: int,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[MutationCandidateResponse]:
    try:
        return service.create_candidates(db, raw_product_id, user_id=user_id, use_own_api_key=use_own_api_key)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/api/products/{raw_product_id}/mutation-candidates",
    response_model=list[MutationCandidateResponse],
)
def list_mutation_candidates(raw_product_id: int, db: Session = Depends(get_db)) -> list[MutationCandidateResponse]:
    return service.list_candidates(db, raw_product_id)


@router.get(
    "/api/products/{raw_product_id}/mutation-candidates/preview",
    response_model=MutationGenerationPreviewResponse,
)
def preview_mutation_candidates(
    raw_product_id: int,
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> MutationGenerationPreviewResponse:
    return service.preview_generation(db, raw_product_id, user_id=user_id, use_own_api_key=use_own_api_key)


@router.post(
    "/api/mutation-candidates/{candidate_id}/select",
    response_model=MutationCandidateResponse,
)
def select_mutation_candidate(candidate_id: int, db: Session = Depends(get_db)) -> MutationCandidateResponse:
    return service.select_candidate(db, candidate_id)


@router.post(
    "/api/mutations/generate-selected",
    response_model=GenerateSelectedMutationsResponse,
)
def generate_selected_mutations(
    user_id: int | None = Query(default=None),
    use_own_api_key: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> GenerateSelectedMutationsResponse:
    return service.generate_selected(db, user_id=user_id, use_own_api_key=use_own_api_key)
