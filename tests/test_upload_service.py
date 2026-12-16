from upload_service import MediaUploadRequest, prepare_creator_upload


class FakeStorage:
    def __init__(self):
        self.calls = []

    def create_bucket(self, name):
        self.calls.append(("bucket", name))

    def create_upload(self, bucket, key):
        self.calls.append(("create", bucket, key))
        return {"upload_id": "u-17"}

    def presign_part(self, upload_id, part_number):
        self.calls.append(("part", upload_id, part_number))
        return {"url": f"https://upload.invalid/{upload_id}/{part_number}"}


def test_creator_upload_exposes_ordered_parts_and_state():
    storage = FakeStorage()
    result = prepare_creator_upload(MediaUploadRequest("creator-9", "videos/launch.mp4", 3), storage)
    assert result["status"] == "awaiting_parts"
    assert [part["part_number"] for part in result["parts"]] == [1, 2, 3]
    assert storage.calls[:2] == [("bucket", "creator-media"), ("create", "creator-media", "videos/launch.mp4")]


def test_storage_multipart_request_bodies(monkeypatch):
    from infrai_storage import StorageClient

    monkeypatch.setenv("INFRAI_API_KEY", "test-key")
    storage = StorageClient()
    calls = []
    monkeypatch.setattr(storage, "_call", lambda *args: calls.append(args))
    storage.create_upload("media", "videos/launch.mp4")
    storage.presign_part("u-17", 2)
    assert calls == [
        ("POST", "/v1/storage/multipart/create/media", {"key": "videos/launch.mp4"}),
        ("POST", "/v1/storage/multipart/presign_part/u-17/2", {"upload_id": "u-17", "part_number": 2}),
    ]
