import json
from unittest.mock import Mock

import smugmug_actions.image as image_module


def test_thumbnail_default_with_image(monkeypatch):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"Response": {"AlbumImage": {"ThumbnailUrl": "thumb"}}}
    get = Mock(return_value=response)
    monkeypatch.setattr(image_module.requests, "get", get)
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    result = image_module.thumbnail("album", None)

    assert json.loads(result["body"]) == {"ThumbnailUrl": "thumb"}
    assert get.call_args.kwargs["params"]["APIKey"] == "key"


def test_thumbnail_default_without_album_image(monkeypatch):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"Response": {"Other": "value"}}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    assert json.loads(image_module.thumbnail("album", None)["body"]) == {"Other": "value"}


def test_thumbnail_beta_found_and_missing(monkeypatch):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"Response": {"AlbumImage": {"ImageKey": "image"}}}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    assert json.loads(image_module.thumbnail("album", "beta")["body"]) == {"ImageKey": "image"}

    response.json.return_value = {"Response": {}}
    assert image_module.thumbnail("album", "beta") == {"statusCode": 404, "body": '"no image"'}


def test_thumbnail_invalid_and_failed_response(monkeypatch):
    response = Mock(ok=True, status_code=200, text="invalid")
    response.json.return_value = {}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")
    monkeypatch.setattr(image_module, "log", Mock())

    assert image_module.thumbnail("album", None) == {"statusCode": 404, "body": '"invalid"'}
    response = Mock(ok=False, status_code=503, text="offline")
    image_module.requests.get.return_value = response
    assert image_module.thumbnail("album", None) == {"statusCode": 503, "body": '"offline"'}


def test_largest_image_found_and_missing(monkeypatch):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"Response": {"LargestImage": {"Url": "url"}}}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    result = image_module.largestImage("image", "café")
    assert json.loads(result["body"]) == {"url": "url", "caption": "café"}

    response.json.return_value = {"Response": {"Other": "value"}}
    assert json.loads(image_module.largestImage("image", "caption")["body"]) == {"Other": "value"}


def test_largest_image_failed_response(monkeypatch):
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=Mock(
        ok=False, status_code=503, text="offline"
    )))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    assert image_module.largestImage("image", "caption") == {
        "statusCode": 503, "body": '"offline"'
    }


def test_image_success_calls_largest_image(monkeypatch):
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"Response": {"AlbumImage": {
        "ImageKey": "image-key",
        "FormattedValues": {"Caption": {"text": "caption"}},
    }}}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")
    largest = Mock(return_value={"statusCode": 200, "body": "image"})
    monkeypatch.setattr(image_module, "largestImage", largest)

    assert image_module.image("album") == {"statusCode": 200, "body": "image"}
    largest.assert_called_once_with("image-key", "caption")


def test_image_no_album_image_and_invalid_response(monkeypatch):
    response = Mock(ok=True, status_code=200, text="invalid")
    response.json.return_value = {"Response": {"Other": "value"}}
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=response))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    assert json.loads(image_module.image("album")["body"]) == {"Other": "value"}

    response.json.return_value = {}
    monkeypatch.setattr(image_module, "log", Mock())
    assert image_module.image("album") == {"statusCode": 404, "body": '"invalid"'}


def test_image_failed_response(monkeypatch):
    monkeypatch.setattr(image_module.requests, "get", Mock(return_value=Mock(
        ok=False, status_code=503, text="offline"
    )))
    monkeypatch.setattr(image_module, "getApiKey", lambda: "key")

    assert image_module.image("album") == {"statusCode": 503, "body": '"offline"'}
