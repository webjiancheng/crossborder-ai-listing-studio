from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.database import ExportJob, ModelProvider, PromptTemplate, UsageRecord, User
from app.prompts import PromptRenderer
from app.providers import ModelRouter
from app.providers.provider_registry import PROVIDER_CAPABILITIES
from app.schemas.api_design import (
    ExportJobCreateRequest,
    ExportJobResponse,
    ExportFieldConfigPageResponse,
    ExportPreviewRequest,
    ExportPreviewResponse,
    MembershipCurrentResponse,
    ModelProviderCreateRequest,
    ModelProviderResponse,
    ModelProviderTestRequest,
    ModelProviderTestResponse,
    PromptTemplateResponse,
    PromptTemplateUpdateRequest,
    UsageTodayResponse,
)
from app.schemas.export_field_config import ExportFieldConfigResponse
from app.services import ExportFieldService, ExportService, MembershipService

router = APIRouter(tags=["meta"])
membership_service = MembershipService()
export_service = ExportService()
export_field_service = ExportFieldService()
prompt_renderer = PromptRenderer()
model_router = ModelRouter()


@router.get("/api/model-providers", response_model=list[ModelProviderResponse], tags=["model-providers"])
def list_model_providers(db: Session = Depends(get_db)) -> list[ModelProviderResponse]:
    providers = db.query(ModelProvider).order_by(ModelProvider.id.asc()).all()
    if providers:
        return [_to_model_provider_response(item) for item in providers]

    seeded: list[ModelProvider] = []
    for capability in PROVIDER_CAPABILITIES.values():
        provider = ModelProvider(
            provider_key=capability.provider_key,
            provider_name=capability.provider_name,
            provider_type="mock",
            base_url=None,
            api_key=None,
            model_name=None,
            config_json="{}",
            is_free=capability.is_free,
            is_local=capability.is_local,
            supports_text=capability.supports_text,
            supports_vision=capability.supports_vision,
            supports_image=capability.supports_image,
            supports_embedding=capability.supports_embedding,
            is_enabled=True,
        )
        db.add(provider)
        seeded.append(provider)
    db.commit()
    for item in seeded:
        db.refresh(item)
    return [_to_model_provider_response(item) for item in seeded]


@router.post(
    "/api/model-providers",
    response_model=ModelProviderResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["model-providers"],
)
def create_model_provider(payload: ModelProviderCreateRequest, db: Session = Depends(get_db)) -> ModelProviderResponse:
    provider = ModelProvider(**payload.model_dump())
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return _to_model_provider_response(provider)


@router.post("/api/model-providers/test", response_model=ModelProviderTestResponse, tags=["model-providers"])
def test_model_provider(payload: ModelProviderTestRequest, db: Session = Depends(get_db)) -> ModelProviderTestResponse:
    result = model_router.test_provider(
        db,
        provider_key=payload.provider_key,
        task_type=payload.task_type,
        prompt=payload.prompt,
        context=payload.context,
        model_type=payload.model_type,
        savings_mode=payload.savings_mode,
    )
    return ModelProviderTestResponse(**result)


@router.get("/api/prompts", response_model=list[PromptTemplateResponse], tags=["prompts"])
def list_prompts(db: Session = Depends(get_db)) -> list[PromptTemplateResponse]:
    prompts = db.query(PromptTemplate).order_by(PromptTemplate.id.asc()).all()
    if not prompts:
        prompts = prompt_renderer.sync_defaults_to_db(db)
    return [_to_prompt_response(item) for item in prompts]


@router.get(
    "/api/export-field-configs",
    response_model=ExportFieldConfigPageResponse,
    tags=["export"],
)
def list_export_field_configs(
    platform: str = Query("temu"),
    template_code: str = Query("non_apparel"),
    db: Session = Depends(get_db),
) -> ExportFieldConfigPageResponse:
    fields = export_field_service.list_configs(db, platform=platform, template_code=template_code)
    return ExportFieldConfigPageResponse(
        platform=platform,
        template_code=template_code,
        fields=[item.model_dump(mode="json") for item in fields],
    )


@router.put("/api/prompts/{prompt_id}", response_model=PromptTemplateResponse, tags=["prompts"])
def update_prompt(
    prompt_id: int,
    payload: PromptTemplateUpdateRequest,
    db: Session = Depends(get_db),
) -> PromptTemplateResponse:
    prompt = db.get(PromptTemplate, prompt_id)
    if prompt is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="prompt not found")
    prompt.content = payload.content
    prompt.variables_json = payload.variables_json
    prompt.is_active = payload.is_active
    db.commit()
    db.refresh(prompt)
    return _to_prompt_response(prompt)


@router.get("/api/membership/current", response_model=MembershipCurrentResponse, tags=["membership"])
def get_current_membership(
    user_id: int = Query(1),
    db: Session = Depends(get_db),
) -> MembershipCurrentResponse:
    membership_service.ensure_default_plans(db)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"user {user_id} not found")
    resolved = membership_service.resolve_user_membership(db, user_id=user_id)
    return MembershipCurrentResponse(
        user_id=user_id,
        plan_key=resolved.plan_key,
        rules_json=resolved.rules.to_json(),
    )


@router.get("/api/usage/today", response_model=UsageTodayResponse, tags=["usage"])
def get_usage_today(
    user_id: int = Query(1),
    db: Session = Depends(get_db),
) -> UsageTodayResponse:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"user {user_id} not found")

    totals: dict[str, float] = defaultdict(float)
    rows = db.query(UsageRecord).filter(UsageRecord.user_id == user_id).all()
    for row in rows:
        if row.usage_type:
            totals[row.usage_type] += float(row.usage_amount or 0.0)
    return UsageTodayResponse(user_id=user_id, usage=dict(totals))


@router.post("/api/export/jobs", response_model=ExportJobResponse, status_code=status.HTTP_201_CREATED, tags=["export"])
def create_export_job(payload: ExportJobCreateRequest, db: Session = Depends(get_db)) -> ExportJobResponse:
    try:
        job = export_service.export_listing_to_xlsx(
            db,
            listing_product_id=payload.listing_product_id,
            platform=payload.platform,
            template_key=payload.template_key,
            user_id=payload.user_id,
            user_id_for_guard=payload.user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _to_export_job_response(job)


@router.post("/api/export/preview", response_model=ExportPreviewResponse, tags=["export"])
def preview_export(payload: ExportPreviewRequest, db: Session = Depends(get_db)) -> ExportPreviewResponse:
    preview = export_service.preview_export_listing(
        db,
        listing_product_id=payload.listing_product_id,
        platform=payload.platform,
        template_key=payload.template_key,
        settings=payload.settings,
        custom=payload.custom,
        user_id=payload.user_id,
    )
    return ExportPreviewResponse(**preview)


def _to_model_provider_response(provider: ModelProvider) -> ModelProviderResponse:
    return ModelProviderResponse(
        id=provider.id,
        provider_key=provider.provider_key,
        provider_name=provider.provider_name,
        provider_type=provider.provider_type,
        base_url=provider.base_url,
        api_key_masked=_mask_api_key(provider.api_key),
        model_name=provider.model_name,
        config_json=provider.config_json,
        is_free=provider.is_free,
        is_local=provider.is_local,
        supports_text=provider.supports_text,
        supports_vision=provider.supports_vision,
        supports_image=provider.supports_image,
        supports_embedding=provider.supports_embedding,
        is_enabled=provider.is_enabled,
        created_at=provider.created_at,
        updated_at=provider.updated_at,
    )


def _to_prompt_response(prompt: PromptTemplate) -> PromptTemplateResponse:
    return PromptTemplateResponse(
        id=prompt.id,
        template_key=prompt.template_key,
        template_name=prompt.template_name,
        scene=prompt.scene,
        content=prompt.content,
        variables_json=prompt.variables_json,
        is_active=prompt.is_active,
        created_at=prompt.created_at,
        updated_at=prompt.updated_at,
    )


def _to_export_job_response(job: ExportJob) -> ExportJobResponse:
    return ExportJobResponse(
        id=job.id,
        user_id=job.user_id,
        listing_product_id=job.listing_product_id,
        platform=job.platform,
        template_key=job.template_key,
        export_path=job.export_path,
        status=job.status,
        error_message=job.error_message,
        created_at=job.created_at,
        updated_at=job.updated_at,
    )


def _mask_api_key(api_key: str | None) -> str | None:
    if not api_key:
        return None
    if len(api_key) <= 6:
        return "***"
    return f"{api_key[:3]}***{api_key[-4:]}"
