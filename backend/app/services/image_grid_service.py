from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.models.database import ImageGrid, ImageGridItem, ListingProduct
from app.schemas.image_grid import ImageGridItemResponse, ImageGridResponse, SplitImageGridResponse


class ImageGridService:
    def __init__(self, storage_root: Path | None = None) -> None:
        self.storage_root = storage_root or Path(__file__).resolve().parents[3] / "storage" / "images"
        self.storage_root.mkdir(parents=True, exist_ok=True)

    def create_grid(self, db: Session, listing_id: int) -> ImageGridResponse:
        listing = db.get(ListingProduct, listing_id)
        if listing is None:
            raise ValueError(f"listing_product {listing_id} not found")

        grid_path = self.storage_root / f"listing_{listing_id}_grid.png"
        self._create_placeholder_grid(grid_path, listing.title_cn or listing.title_en or f"Listing {listing_id}")

        grid = ImageGrid(
            listing_product_id=listing_id,
            image_path=str(grid_path),
            source_type="mock_placeholder",
            prompt=f"four-grid placeholder for listing {listing_id}",
            model_provider="mock",
            status="created",
        )
        db.add(grid)
        db.commit()
        db.refresh(grid)
        return self._to_grid_response(grid)

    def split_grid(self, db: Session, grid_id: int) -> SplitImageGridResponse:
        grid = db.get(ImageGrid, grid_id)
        if grid is None:
            raise ValueError(f"image_grid {grid_id} not found")
        if not grid.image_path:
            raise ValueError(f"image_grid {grid_id} has no image path")

        image_path = Path(grid.image_path)
        if not image_path.exists():
            raise ValueError(f"image grid file {grid.image_path} not found")

        with Image.open(image_path) as image:
            width, height = image.size
            if width != 1024 or height != 1024:
                raise ValueError("image grid must be 1024x1024")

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
                item = ImageGridItem(
                    grid_id=grid_id,
                    image_path=str(tile_path),
                    grid_position=index,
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

    def _create_placeholder_grid(self, path: Path, title: str) -> None:
        image = Image.new("RGB", (1024, 1024), color=(248, 248, 248))
        draw = ImageDraw.Draw(image)
        colors = [(214, 232, 255), (228, 245, 214), (255, 236, 214), (245, 220, 233)]
        labels = [
            "Main Image",
            "Scene Image",
            "Selling Point",
            "SKU / Package",
        ]
        boxes = [
            (0, 0, 512, 512),
            (512, 0, 1024, 512),
            (0, 512, 512, 1024),
            (512, 512, 1024, 1024),
        ]
        for color, label, box in zip(colors, labels, boxes):
            draw.rectangle(box, fill=color, outline=(80, 80, 80), width=4)
            draw.text((box[0] + 24, box[1] + 24), label, fill=(30, 30, 30))
        draw.text((24, 492), title[:48], fill=(30, 30, 30))
        image.save(path)

    def _to_grid_response(self, grid: ImageGrid) -> ImageGridResponse:
        return ImageGridResponse(
            id=grid.id,
            listing_product_id=grid.listing_product_id,
            image_path=grid.image_path,
            source_type=grid.source_type,
            prompt=grid.prompt,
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
            selected=item.selected,
            created_at=item.created_at,
            updated_at=item.updated_at,
        )
