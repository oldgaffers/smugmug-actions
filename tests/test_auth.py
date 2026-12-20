from unittest.mock import Mock

import smugmug_actions.auth as auth


def test_get_secret_ssm_reads_and_caches_api_key(monkeypatch):
    auth.apiKey = ""
    names = {
        "/SMUGMUG/API_KEY/KEY": "key",
        "/SMUGMUG/API_KEY/SECRET": "key-secret",
        "/SMUGMUG/ACCESS_TOKEN/TOKEN": "token",
        "/SMUGMUG/ACCESS_TOKEN/SECRET": "token-secret",
    }
    client = Mock()
    client.get_parameter.side_effect = lambda **kwargs: {
        "Parameter": {"Value": names[kwargs["Name"]]}
    }
    monkeypatch.setattr(auth, "ssm", client)

    result = auth.get_secret_ssm()

    assert result == {
        "api-key": "key",
        "api-key-secret": "key-secret",
        "access_token": "token",
        "access_token_secret": "token-secret",
    }
    assert client.get_parameter.call_count == 4
    assert all(call.kwargs["WithDecryption"] for call in client.get_parameter.call_args_list)


def test_get_secret_ssm_reuses_cached_api_key(monkeypatch):
    auth.apiKey = "cached-key"
    client = Mock()
    client.get_parameter.side_effect = [
        {"Parameter": {"Value": "key-secret"}},
        {"Parameter": {"Value": "token"}},
        {"Parameter": {"Value": "token-secret"}},
    ]
    monkeypatch.setattr(auth, "ssm", client)

    result = auth.get_secret_ssm()

    assert result["api-key"] == "cached-key"
    assert client.get_parameter.call_count == 3


def test_get_requests_handler(monkeypatch):
    monkeypatch.setattr(auth, "get_secret_ssm", lambda: {
        "api-key": "key",
        "api-key-secret": "key-secret",
        "access_token": "token",
        "access_token_secret": "token-secret",
    })
    session = object()
    factory = Mock(return_value=session)
    monkeypatch.setattr(auth, "OAuth1Session", factory)

    assert auth.getRequestsHandler() is session
    factory.assert_called_once_with(
        "key",
        client_secret="key-secret",
        resource_owner_key="token",
        resource_owner_secret="token-secret",
    )


def test_get_api_key_reads_when_not_cached(monkeypatch):
    auth.apiKey = ""
    client = Mock()
    client.get_parameter.return_value = {"Parameter": {"Value": "fresh-key"}}
    monkeypatch.setattr(auth, "ssm", client)

    assert auth.getApiKey() == "fresh-key"
    client.get_parameter.assert_called_once_with(
        Name="/SMUGMUG/API_KEY/KEY", WithDecryption=True
    )


def test_get_api_key_uses_cached_value(monkeypatch):
    auth.apiKey = "cached-key"
    client = Mock()
    monkeypatch.setattr(auth, "ssm", client)

    assert auth.getApiKey() == "cached-key"
    client.get_parameter.assert_not_called()
