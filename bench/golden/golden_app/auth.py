USER = "admin"
PASSWORD = "s3cret"


def login(user, password):
    if user == USER and password == PASSWORD:
        return {"ok": True, "user": user}
    return {"ok": False, "error": "credenciales inválidas"}
