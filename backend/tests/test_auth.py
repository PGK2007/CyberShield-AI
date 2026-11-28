def test_register_login_me(client):
    r = client.post("/api/v1/auth/register", json={"email": "a@example.com", "password": "Passw0rd!", "full_name": "A"})
    assert r.status_code == 201 and r.json()["user"]["role"] == "user"
    assert "hashed_password" not in r.text
    r = client.post("/api/v1/auth/login", json={"email": "a@example.com", "password": "Passw0rd!"})
    assert r.status_code == 200
    tok = r.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok}"})
    assert me.status_code == 200 and me.json()["email"] == "a@example.com"


def test_duplicate_register_conflict(client):
    body = {"email": "dup@example.com", "password": "Passw0rd!"}
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_wrong_password_and_bad_token(client):
    client.post("/api/v1/auth/register", json={"email": "w@example.com", "password": "Passw0rd!"})
    assert client.post("/api/v1/auth/login", json={"email": "w@example.com", "password": "nope-nope"}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401
    assert client.get("/api/v1/auth/me").status_code == 401


def test_weak_password_rejected(client):
    assert client.post("/api/v1/auth/register", json={"email": "x@example.com", "password": "short"}).status_code == 422


def test_password_is_hashed():
    from app.core.security import hash_password, verify_password
    h = hash_password("Secret@123")
    assert h != "Secret@123" and verify_password("Secret@123", h) and not verify_password("x", h)
