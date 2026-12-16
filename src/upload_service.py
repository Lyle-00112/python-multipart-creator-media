from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from infrai_storage import StorageClient


@dataclass(frozen=True)
class MediaUploadRequest:
    creator_id: str
    media_key: str
    part_count: int


def prepare_creator_upload(request: MediaUploadRequest, storage: StorageClient, bucket: str = "creator-media") -> Dict[str, Any]:
    """Return signed part URLs and a stable completion record for a creator asset."""
    if request.part_count < 1:
        raise ValueError("part_count must be positive")
    storage.create_bucket(bucket)
    session = storage.create_upload(bucket, request.media_key)
    upload_id = session["upload_id"]
    signed: List[Dict[str, Any]] = []
    for number in range(1, request.part_count + 1):
        signed.append({"part_number": number, "url": storage.presign_part(upload_id, number)["url"]})
    return {"creator_id": request.creator_id, "media_key": request.media_key, "upload_id": upload_id, "parts": signed, "status": "awaiting_parts"}


def complete_creator_upload(upload_id: str, parts: List[Dict[str, Any]], storage: StorageClient) -> Any:
    """Commit provider part metadata once all bytes have arrived."""
    return storage.complete_upload(upload_id, parts)
