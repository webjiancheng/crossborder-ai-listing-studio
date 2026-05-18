from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw
from sqlalchemy.orm import Session

from app.models.database import ListingProduct, ProductImage, Sku


class ListingImageService:
    def __init__(self, storage_root: Path | None = None) -> None:
        self.storage_root = storage_root or Path(__file__).resolve().parents[3] / "storage" / "images"
        self.storage_root.mkdir(parents=True, exist_ok=True)

    def generate_images(
        self,
        db: Session,
        *,
        listing_id: int,
        image_types: list[str],
        sku_ids: list[int] | None = None,
    ) -> list[ProductImage]:
        listing = db.get(ListingProduct, listing_id)
        if listing is None:
            raise ValueError(f"listing {listing_id} not found")

        created: list[ProductImage] = []
        normalized = {self._normalize_type(item) for item in image_types if item}

        if "four_grid" in normalized:
            # four-grid is handled via ImageGridService endpoint; keep here as no-op.
            normalized.remove("four_grid")

        if "main" in normalized:
            created.extend(self._create_listing_images(db, listing_id, image_type="main", count=1, label="MAIN"))
        if "carousel" in normalized:
            created.extend(self._create_listing_images(db, listing_id, image_type="carousel", count=3, label="CAROUSEL"))
        if "detail" in normalized:
            created.extend(self._create_listing_images(db, listing_id, image_type="detail", count=3, label="DETAIL"))
        if "size" in normalized:
            created.extend(self._create_listing_images(db, listing_id, image_type="size", count=1, label="SIZE BASE (no text)"))
        if "package" in normalized:
            created.extend(self._create_listing_images(db, listing_id, image_type="package", count=1, label="PACKAGE"))
        if "sku" in normalized:
            created.extend(self._create_sku_images(db, listing_id, sku_ids=sku_ids))

        db.flush()
        return created

    def _create_listing_images(
        self,
        db: Session,
        listing_id: int,
        *,
        image_type: str,
        count: int,
        label: str,
    ) -> list[ProductImage]:
        created: list[ProductImage] = []
        for index in range(1, count + 1):
            filename = f"listing_{listing_id}_{image_type}_{index}.png"
            path = self.storage_root / filename
            self._write_placeholder(path, title=f"Listing {listing_id}", subtitle=f"{label} #{index}", hint=image_type)
            row = ProductImage(
                listing_product_id=listing_id,
                image_type=image_type,
                image_path=str(path),
                source_type="mock_placeholder",
                prompt=f"mock_prompt:{image_type}",
                negative_prompt="no logo, no watermark, no text",
                model_provider="mock",
                sort_order=index,
                selected=(image_type == "main" and index == 1),
            )
            db.add(row)
            created.append(row)
        return created

    def _create_sku_images(
        self,
        db: Session,
        listing_id: int,
        *,
        sku_ids: list[int] | None,
    ) -> list[ProductImage]:
        query = db.query(Sku).filter(Sku.listing_product_id == listing_id).order_by(Sku.id.asc())
        if sku_ids:
            query = query.filter(Sku.id.in_(sku_ids))
        skus = query.all()

        created: list[ProductImage] = []
        for sku in skus:
            filename = f"listing_{listing_id}_sku_{sku.id}.png"
            path = self.storage_root / filename
            sku_label = sku.sku_code or f"SKU-{sku.id}"
            self._write_placeholder(path, title=f"Listing {listing_id}", subtitle=f"SKU PREVIEW: {sku_label}", hint="sku")
            row = ProductImage(
                listing_product_id=listing_id,
                image_type="sku",
                image_path=str(path),
                source_type="mock_placeholder",
                prompt=f"mock_prompt:sku:{sku_label}",
                negative_prompt="no logo, no watermark, no text",
                model_provider="mock",
                sort_order=10,
                selected=False,
            )
            db.add(row)
            db.flush()
            sku.preview_image_id = row.id
            created.append(row)
        return created

    def _write_placeholder(self, path: Path, *, title: str, subtitle: str, hint: str) -> None:
        image = Image.new("RGB", (1024, 1024), color=(250, 250, 250))
        draw = ImageDraw.Draw(image)
        draw.rectangle((40, 40, 984, 984), outline=(80, 80, 80), width=6)
        draw.text((72, 86), title[:60], fill=(30, 30, 30))
        draw.text((72, 132), subtitle[:80], fill=(30, 30, 30))
        draw.text((72, 950), f"mock:{hint}", fill=(120, 120, 120))
        image.save(path)

    def _normalize_type(self, value: str) -> str:
        lowered = value.strip().lower()
        aliases = {
            "main_image": "main",
            "carousel_image": "carousel",
            "sku_image": "sku",
            "detail_image": "detail",
            "size_image": "size",
            "package_image": "package",
        }
        return aliases.get(lowered, lowered)

