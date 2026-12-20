from unittest.mock import Mock

import smugmug_actions.mail as mail


def test_remove_non_ascii():
    assert mail.remove_non_ascii("boat café\n") == "boat caf\n"


def test_send_email(monkeypatch):
    values = {
        "MAIL_HOST": "mail.test",
        "MAIL_PORT": "465",
        "MAIL_USER": "user@mail.test",
        "MAIL_PASSWORD": "password",
    }
    client = Mock()
    client.get_parameter.side_effect = lambda **kwargs: {
        "Parameter": {"Value": values[kwargs["Name"]]}
    }
    monkeypatch.setattr(mail, "ssm", client)
    server = Mock()
    smtp = Mock(return_value=server)
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", smtp)

    mail.send_email("https://www.smugmug.com/album/boat-1", "owner@mail.test", "café")

    smtp.assert_called_once_with("mail.test", 465)
    server.login.assert_called_once_with("user@mail.test", "password")
    sent = server.sendmail.call_args.args[2]
    assert "Subject: new photo for boat boat-1" in sent
    assert "owner@mail.test has uploaded a photo for boat boat-1." in sent
    assert "copyright was claimed as caf" in sent
    server.quit.assert_called_once_with()
    assert client.get_parameter.call_count == 4


def test_send_email_sendmail_error_is_reported(monkeypatch, capsys):
    values = {
        "MAIL_HOST": "mail.test",
        "MAIL_PORT": "465",
        "MAIL_USER": "user@mail.test",
        "MAIL_PASSWORD": "password",
    }
    monkeypatch.setattr(mail, "ssm", Mock(get_parameter=lambda **kwargs: {
        "Parameter": {"Value": values[kwargs["Name"]]}
    }))
    server = Mock()
    server.sendmail.side_effect = OSError("send failed")
    monkeypatch.setattr(mail.smtplib, "SMTP_SSL", Mock(return_value=server))

    mail.send_email("https://www.smugmug.com/album/boat-1", "owner@mail.test", "OGA")

    assert "error sending email" in capsys.readouterr().out
    server.quit.assert_called_once_with()
