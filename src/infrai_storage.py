"""Small typed client for the storage calls used by the upload service."""
from __future__ import annotations

import json
import os
import time
from typing import Any, Dict, Iterable, List
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class StorageClient:
    def __init__(self, base_url: str = "https://api.infrai.cc") -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = os.environ["INFRAI_API_KEY"]

    def _call(self, method: str, path: str, body: Dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        for attempt in range(4):
            req = Request(self.base_url + path, data=payload, method=method)
            req.add_header("Authorization", "Bearer " + self.api_key)
            req.add_header("Content-Type", "application/json")
            try:
                with urlopen(req, timeout=30) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except HTTPError as exc:
                status, raw, headers = exc.code, exc.read(), exc.headers
            except URLError as exc:
                if attempt == 3:
                    raise RuntimeError(f"transport error: {exc.reason}") from exc
                time.sleep(2 ** attempt)
                continue
            env = json.loads(raw.decode())
            if not env.get("ok"):
                error = env.get("error", {})
                if status == 429 and attempt < 3:
                    delay = int(headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return env.get("data")
        raise RuntimeError("request retries exhausted")

    def create_bucket(self, name: str) -> Any:
        return self._call("POST", "/v1/storage/bucket/create", {"name": name})

    def create_upload(self, bucket: str, key: str) -> Any:
        return self._call("POST", f"/v1/storage/multipart/create/{bucket}", {"key": key})

    def presign_part(self, upload_id: str, part_number: int) -> Any:
        # Public idiom: storage.multipart.presign_part
        return self._call("POST", f"/v1/storage/multipart/presign_part/{upload_id}/{part_number}", {"upload_id": upload_id, "part_number": part_number})

    def complete_upload(self, upload_id: str, parts: Iterable[Dict[str, Any]]) -> Any:
        return self._call("POST", f"/v1/storage/multipart/complete/{upload_id}", {"parts": list(parts)})
