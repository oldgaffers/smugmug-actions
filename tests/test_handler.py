import base64
import json
from unittest.mock import Mock

import smugmug_actions.handler as handler


def test_upload_album_key_metadata(monkeypatch):
    body = Mock()
    monkeypatch.setattr(handler.s3, "get_object", Mock(return_value={
        "Metadata": {"albumkey": "album", "copyright": "Owner", "keywords": base64.b64encode(b"boat").decode()},
        "Body": body,
        "ContentType": "image/jpeg",
        "ContentLength": 8,
    }))
    upload = Mock(return_value="https://smugmug.test/image")
    email = Mock()
    monkeypatch.setattr(handler, "uploadToSmugMug", upload)
    monkeypatch.setattr(handler, "send_email", email)

    assert handler.upload("bucket", "owner@example.test/photo.jpg") is None
    upload.assert_called_once_with("photo.jpg", "album", "Owner", "boat", body, "image/jpeg", 8)
    email.assert_called_once_with("https://smugmug.test/image", "owner@example.test", "Owner")


def test_upload_uuid_metadata_copies_to_public_bucket(monkeypatch):
    monkeypatch.setattr(handler.s3, "get_object", Mock(return_value={
        "Metadata": {"uuid": "uuid-1", "id": "42"},
        "Body": object(),
    }))
    copier = Mock()
    monkeypatch.setattr(handler.s3, "copy_object", copier)

    result = handler.upload("incoming", "user/photo.png")

    assert result == {
        "statusCode": 201,
        "body": json.dumps("s3://boatregister-public/42/uuid-1.png"),
    }
    copier.assert_called_once_with(
        CopySource={"Bucket": "incoming", "Key": "user/photo.png"},
        Bucket="boatregister-public",
        Key="42/uuid-1.png",
    )


def test_upload_without_supported_metadata(monkeypatch):
    monkeypatch.setattr(handler.s3, "get_object", Mock(return_value={"Metadata": {}}))

    assert handler.upload("bucket", "user/photo.jpg") is None


def request(method, path=None, **kwargs):
    event = {"requestContext": {"http": {"method": method}}}
    if path is not None:
        event["requestContext"]["http"]["path"] = path
    event.update(kwargs)
    return event


def test_lambda_handler_s3_event_decodes_key(monkeypatch):
    upload = Mock(return_value="uploaded")
    monkeypatch.setattr(handler, "upload", upload)
    event = {"Records": [{"s3": {"bucket": {"name": "bucket"}, "object": {"key": "user%40mail/photo+one.jpg"}}}]}

    assert handler.lambda_handler(event, None) == "uploaded"
    upload.assert_called_once_with("bucket", "user@mail/photo one.jpg")


def test_lambda_handler_get_routes(monkeypatch):
    thumbnail = Mock(return_value="thumbnail")
    image = Mock(return_value="image")
    get_album = Mock(return_value="album")
    monkeypatch.setattr(handler, "thumbnail", thumbnail)
    monkeypatch.setattr(handler, "image", image)
    monkeypatch.setattr(handler, "getAlbumKey", get_album)
    query = {"album_key": "key", "beta": "1", "name": "Boat", "oga_no": "123"}

    assert handler.lambda_handler(request("GET", "/thumb", queryStringParameters=query), None) == "thumbnail"
    thumbnail.assert_called_once_with("key", "1")
    assert handler.lambda_handler(request("GET", "/li", queryStringParameters=query), None) == "image"
    image.assert_called_once_with("key")
    assert handler.lambda_handler(request("GET", "/album", queryStringParameters=query), None) == "album"
    get_album.assert_called_once_with("Boat", "123")


def test_lambda_handler_unknown_get_and_method():
    query = {"album_key": "key"}
    assert handler.lambda_handler(request("GET", "/unknown", queryStringParameters=query), None) == {
        "statusCode": 400, "body": '"unknown request"'
    }
    assert handler.lambda_handler(request("DELETE"), None) == {
        "statusCode": 400, "body": '"unknown request"'
    }


def test_lambda_handler_post(monkeypatch):
    create = Mock(return_value="created")
    monkeypatch.setattr(handler, "createAlbum", create)

    assert handler.lambda_handler(request("POST", body='{"name":"Boat","oga_no":"123"}'), None) == "created"
    create.assert_called_once_with("Boat", "123")
