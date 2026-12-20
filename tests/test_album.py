import json
from unittest.mock import Mock

import smugmug_actions.album as album


def test_create_album_created(monkeypatch):
    session = Mock()
    session.post.return_value.status_code = 201
    session.post.return_value.json.return_value = {
        "Response": {"Album": {"AlbumKey": "key-1"}}
    }
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    result = album.createAlbum("Boat", "123")

    assert result["statusCode"] == 201
    assert result["body"] == {"oga_no": "123", "albumKey": "key-1"}
    assert json.loads(session.post.call_args.args[1]) == {
        "UrlName": "OGA-123",
        "Name": "Boat (123)",
    }


def test_create_album_conflict(monkeypatch):
    response = Mock(status_code=409)
    response.json.return_value = {
        "Conflicts": {
            "/api/v2/folder/user/oga/Boats!albums": {
                "Album": {"AlbumKey": "key-1", "Name": "Boat", "UrlName": "OGA-123"}
            }
        }
    }
    session = Mock()
    session.post.return_value = response
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    result = album.createAlbum("Boat", "123")

    assert result["statusCode"] == 409
    assert result["body"]["albumKey"] == "key-1"
    assert result["body"]["urlName"] == "OGA-123"


def test_create_album_error(monkeypatch):
    response = Mock(status_code=500, text="failure")
    session = Mock()
    session.post.return_value = response
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    assert album.createAlbum("Boat", "123") == {
        "statusCode": 500,
        "body": "failure",
    }


def test_get_album_key_found_and_dash_name(monkeypatch):
    session = Mock()
    session.get.return_value = Mock(
        ok=True,
        status_code=200,
        json=lambda: {"Response": {"Album": [{"AlbumKey": "key-1"}]}},
    )
    monkeypatch.setattr(album, "getApiKey", lambda: "api-key")
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    result = album.getAlbumKey("Named album", "-")

    assert result == {"statusCode": 200, "body": '{"albumKey": "key-1"}'}
    assert session.get.call_args.kwargs["params"]["Text"] == "Named album"


def test_get_album_key_empty_results(monkeypatch):
    session = Mock()
    session.get.return_value = Mock(
        ok=True, status_code=200, json=lambda: {"Response": {"Album": []}}
    )
    monkeypatch.setattr(album, "getApiKey", lambda: "api-key")
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    result = album.getAlbumKey("Boat", "123")

    assert json.loads(result["body"]) == {"Response": {"Album": []}}
    assert session.get.call_args.kwargs["params"]["Text"] == "Boat (123)"


def test_get_album_key_invalid_response(monkeypatch):
    response = Mock(ok=True, status_code=200, text="invalid")
    response.json.return_value = {}
    session = Mock()
    session.get.return_value = response
    monkeypatch.setattr(album, "getApiKey", lambda: "api-key")
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    assert album.getAlbumKey("Boat", "123") == {
        "statusCode": 404,
        "body": '"invalid"',
    }


def test_get_album_key_api_error(monkeypatch, capsys):
    session = Mock()
    session.get.return_value = Mock(ok=False, status_code=503, text="unavailable")
    monkeypatch.setattr(album, "getApiKey", lambda: "api-key")
    monkeypatch.setattr(album, "getRequestsHandler", lambda: session)

    assert album.getAlbumKey("Boat", "123") == {
        "statusCode": 503,
        "body": '"unavailable"',
    }
