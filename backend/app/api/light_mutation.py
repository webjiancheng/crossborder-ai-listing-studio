from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.light_mutation import (
    GenerateSelectedMutationsResponse,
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
def create_mutation_candidates(raw_product_id: int, db: Session = Depends(get_db)) -> list[MutationCandidateResponse]:
    try:
        return service.create_candidates(db, raw_product_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/api/mutation-candidates/{candidate_id}/select",
    response_model=MutationCandidateResponse,
)
def select_mutation_candidate(candidate_id: int, db: Session = Depends(get_db)) -> MutationCandidateResponse:
    try:
        return service.select_candidate(db, candidate_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post(
    "/api/mutations/generate-selected",
    response_model=GenerateSelectedMutationsResponse,
)
def generate_selected_mutations(db: Session = Depends(get_db)) -> GenerateSelectedMutationsResponse:
    return service.generate_selected(db)
