from __future__ import annotations

import base64
import re
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, status

from app.db.session import PROJECT_ROOT
from app.schemas.api_design import ScreenshotSyncRequest, ScreenshotSyncResponse

router = APIRouter(tags=["sync"])


@router.post("/sync/screenshot", response_model=ScreenshotSyncResponse, status_code=status.HTTP_201_CREATED)
def upload_screenshot(payload: ScreenshotSyncRequest) -> ScreenshotSyncResponse:
    match = re.match(r"^data:image/(?P<ext>[a-zA-Z0-9+]+);base64,(?P<data>.+)$", payload.dataUrl)
    if not match:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid screenshot payload")

    extension = _normalize_extension(match.group("ext"))
    output_dir = PROJECT_ROOT / "storage" / "screenshots"
    output_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{_sanitize_name(payload.productId)}_{datetime.now().strftime('%Y%m%d%H%M%S%f')}.{extension}"
    output_path = output_dir / filename
    try:
        output_path.write_bytes(base64.b64decode(match.group("data"), validate=True))
    except (ValueError, base64.binascii.Error) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="invalid screenshot payload") from exc

    return ScreenshotSyncResponse(url=f"/storage/screenshots/{filename}")


def _sanitize_name(value: str | int | None) -> str:
    text = str(value or "shot").strip()
    cleaned = re.sub(r"[^0-9A-Za-z._-]+", "_", text).strip("._")
    return cleaned or "shot"


def _normalize_extension(value: str) -> str:
    lowered = value.lower()
    if lowered == "jpeg":
        return "jpg"
    return lowered if lowered in {"png", "jpg", "webp"} else "png"
