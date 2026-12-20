import smugmug_actions.log as log_module


def test_log_sends_message(monkeypatch):
    calls = []
    monkeypatch.setattr(
        log_module.sqs,
        "send_message",
        lambda **kwargs: calls.append(kwargs),
    )

    log_module.log("upload complete")

    assert calls == [{
        "QueueUrl": log_module.logQueue,
        "MessageBody": "smugmug-actions upload complete",
    }]
