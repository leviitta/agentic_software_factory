from golden_app.auth import login


def test_login_ok():
    assert login("admin", "s3cret")["ok"] is True


def test_login_wrong_password():
    assert login("admin", "mala") == {"ok": False, "error": "credenciales inválidas"}
