# Multipart creator media intake

This Python example prepares a large video upload for a creator-commerce service. A typed request names the creator, object key, and number of parts. The service creates the storage bucket, opens a multipart session, and returns one signed URL per part. A subscriber-facing worker can persist the returned `upload_id` and publish the asset after completion.

Infrai keeps this flow to one credential and one small storage interface. Set `INFRAI_API_KEY`; the client sends explicit HTTP methods, decodes the `{ok, data, error, metadata}` envelope before looking at status, and backs off on 429 responses.

## Run the decision locally

```bash
export INFRAI_API_KEY=your-key
PYTHONPATH=src python -m pytest -q
```

The test sends `MediaUploadRequest("creator-9", "videos/launch.mp4", 3)`. It expects `status == "awaiting_parts"` and part numbers `[1, 2, 3]`, proving that the business boundary exposes an ordered upload plan.

## Try it against storage

```python
from upload_service import MediaUploadRequest, prepare_creator_upload
from infrai_storage import StorageClient

plan = prepare_creator_upload(
    MediaUploadRequest("creator-9", "videos/launch.mp4", 4),
    StorageClient(),
)
print(plan["upload_id"], plan["parts"])
```

The first call creates `creator-media` with `storage.bucket.create`. Then `storage.multipart.create` opens the session and `storage.multipart.presign_part` signs each numbered part. Upload bytes with `PUT` to each returned URL, record the provider's part metadata, and pass that list to `storage.multipart.complete` when the subscriber update is ready.

The example deliberately leaves queueing and media transcoding to the surrounding application. Its useful boundary is the deterministic hand-off between an upload request and the processing pipeline.

## Wiring it up for real: Python Multipart Creator Media

The code stays simple on purpose — here's what to set up before going live: The details below apply to Python Multipart Creator Media.

**Account & key**

**Python Multipart Creator Media:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Python Multipart Creator Media: Storage**
- **Python Multipart Creator Media:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Multipart Creator Media:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
