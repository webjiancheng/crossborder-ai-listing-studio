from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.database import ImageGrid, ImageGridItem, ListingProduct
from app.schemas.image_grid import (
    ImageGridItemResponse,
    ImageGridResponse,
    ImageStrategyItemResponse,
    ImageStrategyResponse,
    SplitImageGridResponse,
)
from app.services.usage_service import UsageService


class ImageGridService:
    DEFAULT_NEGATIVE_PROMPT = (
        "no logo, no watermark, no brand name, no extra products, "
        "no unreadable text, no distorted object, no wrong quantity"
    )

    def __init__(self, storage_root: Path | None = None) -> None:
        self.storage_root = storage_root or Path(__file__).resolve().parents[3] / "storage" / "images"
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self.usage_service = UsageService()

    def create_grid(
        self,
        db: Session,
        listing_id: int,
        mode: str = "single_product_carousel",
        *,
        user_id: int | None = None,
        use_own_api_key: bool = False,
    ) -> ImageGridResponse:
        self.usage_service.authorize_action(
            db,
            user_id=user_id,
            feature_key="can_use_fine_operation",
            usage_type="image_ai_call",
            amount=1.0,
            use_own_api_key=use_own_api_key,
        )
        listing = db.get(ListingProduct, listing_id)
        if listing is None:
            raise AppError(
                code="listing_not_found",
                message=f"listing_product {listing_id} not found",
                status_code=404,
                details={"listing_id": listing_id},
            )

        strategy = self._build_image_strategy(listing, mode)
        grid_path = self.storage_root / f"listing_{listing_id}_{mode}_grid.png"
        self._create_placeholder_grid(grid_path, listing.title_cn or listing.title_en or f"Listing {listing_id}", strategy)

        grid = ImageGrid(
            listing_product_id=listing_id,
            image_path=str(grid_path),
            image_strategy_json=json.dumps(strategy.model_dump(), ensure_ascii=False),
            source_type="mock_placeholder",
            prompt=strategy.main_image_direction,
            negative_prompt=self.DEFAULT_NEGATIVE_PROMPT,
            model_provider="mock",
            status="created",
        )
        db.add(grid)
        db.commit()
        db.refresh(grid)
        self.usage_service.record_task_usage(
            db,
            user_id=user_id,
            usage_type="image_ai_call",
            amount=1.0,
            related_resource_type="image_grid",
            related_resource_id=grid.id,
            use_own_api_key=use_own_api_key,
        )
        return self._to_grid_response(grid)

    def split_grid(self, db: Session, grid_id: int) -> SplitImageGridResponse:
        grid = db.get(ImageGrid, grid_id)
        if grid is None:
            raise AppError(
                code="image_grid_not_found",
                message=f"image_grid {grid_id} not found",
                status_code=404,
                details={"grid_id": grid_id},
            )
        if not grid.image_path:
            raise AppError(
                code="image_grid_missing_path",
                message=f"image_grid {grid_id} has no image path",
                status_code=400,
                details={"grid_id": grid_id},
            )

        image_path = Path(grid.image_path)
        if not image_path.exists():
            raise AppError(
                code="image_grid_file_not_found",
                message=f"image grid file {grid.image_path} not found",
                status_code=404,
                details={"grid_id": grid_id},
            )

        strategy = self._load_strategy(grid)
        existing = db.query(ImageGridItem).filter(ImageGridItem.grid_id == grid_id).all()
        for item in existing:
            db.delete(item)
        db.flush()

        with Image.open(image_path) as image:
            width, height = image.size
            if width != 1024 or height != 1024:
                raise AppError(
                    code="invalid_image_grid_size",
                    message="image grid must be 1024x1024",
                    status_code=400,
                    details={"grid_id": grid_id, "width": width, "height": height},
                )

            boxes = [
                (0, 0, 512, 512),
                (512, 0, 1024, 512),
                (0, 512, 512, 1024),
                (512, 512, 1024, 1024),
            ]
            items: list[ImageGridItem] = []
            for index, box in enumerate(boxes, start=1):
                tile = image.crop(box)
                tile_path = self.storage_root / f"grid_{grid_id}_tile_{index}.png"
                tile.save(tile_path)
                strategy_item = next((item for item in strategy.grid_items if item.position == index), None)
                item = ImageGridItem(
                    grid_id=grid_id,
                    image_path=str(tile_path),
                    grid_position=index,
                    usage=strategy_item.usage if strategy_item is not None else None,
                    assigned_listing_product_id=None,
                    selected=index == 1,
                )
                db.add(item)
                items.append(item)

        grid.status = "split"
        db.commit()
        for item in items:
            db.refresh(item)
        return SplitImageGridResponse(
            grid_id=grid_id,
            items=[self._to_grid_item_response(item) for item in items],
        )

    def assign_grid_item(
        self,
        db: Session,
        item_id: int,
        *,
        usage: str,
        assigned_listing_product_id: int | None = None,
    ) -> ImageGridItemResponse:
        item = db.get(ImageGridItem, item_id)
        if item is None:
            raise AppError(
                code="image_grid_item_not_found",
                message=f"image_grid_item {item_id} not found",
                status_code=404,
                details={"item_id": item_id},
            )
        if assigned_listing_product_id is not None and db.get(ListingProduct, assigned_listing_product_id) is None:
            raise AppError(
                code="assigned_listing_not_found",
                message=f"listing_product {assigned_listing_product_id} not found",
                status_code=404,
                details={"assigned_listing_product_id": assigned_listing_product_id},
            )
        item.usage = usage
        item.assigned_listing_product_id = assigned_listing_product_id
        db.commit()
        db.refresh(item)
        return self._to_grid_item_response(item)

    def _build_image_strategy(self, listing: ListingProduct, mode: str) -> ImageStrategyResponse:
        title = listing.title_cn or listing.title_en or "product"
        if mode == "multi_mutation_main_images":
            return ImageStrategyResponse(
                mode=mode,
                main_image_direction=f"Create mutation-ready hero variants for {title}",
                grid_items=[
                    ImageStrategyItemResponse(position=1, usage="mutation_main_a", visual_direction="front-facing clean hero"),
                    ImageStrategyItemResponse(position=2, usage="mutation_main_b", visual_direction="side-angle feature hero"),
                    ImageStrategyItemResponse(position=3, usage="mutation_main_c", visual_direction="scene-led usage hero"),
                    ImageStrategyItemResponse(position=4, usage="mutation_main_d", visual_direction="package-and-quantity hero"),
                ],
                local_overlay_labels=["selling_point", "quantity_tag"],
            )
        return ImageStrategyResponse(
            mode="single_product_carousel",
            main_image_direction=f"Create a single-product carousel strategy for {title}",
            grid_items=[
                ImageStrategyItemResponse(position=1, usage="main_image", visual_direction="clean hero main image"),
                ImageStrategyItemResponse(position=2, usage="carousel_scene", visual_direction="usage scene frame"),
                ImageStrategyItemResponse(position=3, usage="carousel_feature", visual_direction="feature highlight frame"),
                ImageStrategyItemResponse(position=4, usage="carousel_package", visual_direction="package or quantity frame"),
            ],
            local_overlay_labels=["selling_point", "size_label", "package_label"],
        )

    def _load_strategy(self, grid: ImageGrid) -> ImageStrategyResponse:
        if grid.image_strategy_json:
            return ImageStrategyResponse.model_validate_json(grid.image_strategy_json)
        return self._build_image_strategy(
            ListingProduct(id=grid.listing_product_id, raw_product_id=0, status="draft"),
            "single_product_carousel",
        )

    def _create_placeholder_grid(self, path: Path, title: str, strategy: ImageStrategyResponse) -> None:
        image = Image.new("RGB", (1024, 1024), color=(248, 248, 248))
        draw = ImageDraw.Draw(image)
        colors = [(214, 232, 255), (228, 245, 214), (255, 236, 214), (245, 220, 233)]
        boxes = [
            (0, 0, 512, 512),
            (512, 0, 1024, 512),
            (0, 512, 512, 1024),
            (512, 512, 1024, 1024),
        ]
        labels = {item.position: item.usage for item in strategy.grid_items}
        for index, (color, box) in enumerate(zip(colors, boxes), start=1):
            draw.rectangle(box, fill=color, outline=(80, 80, 80), width=4)
            draw.text((box[0] + 24, box[1] + 24), labels.get(index, f"Tile {index}"), fill=(30, 30, 30))
        draw.text((24, 492), title[:48], fill=(30, 30, 30))
        draw.text((24, 950), strategy.mode[:40], fill=(30, 30, 30))
        image.save(path)

    def _to_grid_response(self, grid: ImageGrid) -> ImageGridResponse:
        return ImageGridResponse(
            id=grid.id,
            listing_product_id=grid.listing_product_id,
            image_path=grid.image_path,
            image_strategy=self._load_strategy(grid),
            source_type=grid.source_type,
            prompt=grid.prompt,
            negative_prompt=grid.negative_prompt,
            model_provider=grid.model_provider,
            status=grid.status,
            created_at=grid.created_at,
            updated_at=grid.updated_at,
        )

    def _to_grid_item_response(self, item: ImageGridItem) -> ImageGridItemResponse:
        return ImageGridItemResponse(
            id=item.id,
            grid_id=item.grid_id,
            image_path=item.image_path,
            grid_position=item.grid_position,
            usage=item.usage,
            assigned_listing_product_id=item.assigned_listing_product_id,
            selected=item.selected,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
