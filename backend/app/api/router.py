from fastapi import APIRouter

from app.api.category_matching import router as category_matching_router
from app.api.fine_operation import router as fine_operation_router
from app.api.image_grid import router as image_grid_router
from app.api.light_mutation import router as light_mutation_router
from app.api.meta_routes import router as meta_routes_router
from app.api.products import router as products_router

api_router = APIRouter()
api_router.include_router(products_router)
api_router.include_router(category_matching_router)
api_router.include_router(fine_operation_router)
api_router.include_router(image_grid_router)
api_router.include_router(light_mutation_router)
api_router.include_router(meta_routes_router)


@api_router.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "module": "project-architecture"}
