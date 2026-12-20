from unittest.mock import Mock

import smugmug_actions.upload as upload_module


def test_upload_to_smugmug_success(monkeypatch):
    body = Mock()
    body.read.return_value = b"image bytes"
    session = Mock()
    session.post.return_value = Mock(ok=True, json=lambda: {"Image": {"URL": "image-url"}})
    monkeypatch.setattr(upload_module, "getRequestsHandler", lambda: session)

    result = upload_module.uploadToSmugMug(
        "photo.jpg", "album-key", "Owner", "boat", body, "image/jpeg", 11
    )

    assert result == "image-url"
    kwargs = session.post.call_args.kwargs
    assert kwargs["data"] == b"image bytes"
    assert kwargs["headers"] == {
        "Content-Type": "image/jpeg",
        "Content-Length": "11",
        "X-Smug-AlbumUri": "/api/v2/album/album-key",
        "X-Smug-FileName": "photo.jpg",
        "X-Smug-Caption": "© Owner",
        "X-Smug-Keywords": "boat",
        "X-Smug-Hidden": "true",
        "X-Smug-ResponseType": "JSON",
        "X-Smug-Version": "v2",
    }


def test_upload_to_smugmug_failed_response(monkeypatch):
    body = Mock()
    body.read.return_value = b"image bytes"
    session = Mock()
    session.post.return_value = Mock(ok=False)
    monkeypatch.setattr(upload_module, "getRequestsHandler", lambda: session)

    assert upload_module.uploadToSmugMug(
        "photo.jpg", "album-key", "Owner", "boat", body, "image/jpeg", 11
    ) is None
