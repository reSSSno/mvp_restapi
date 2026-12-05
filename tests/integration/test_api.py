import pytest

pytestmark = pytest.mark.asyncio


async def register(client, email="user@example.com"):
    response = await client.post(
        "/auth/register",
        json={"email": email, "password": "secure123", "name": "Test User"},
    )
    assert response.status_code == 201
    return response.json()


async def login(client, email="user@example.com"):
    response = await client.post(
        "/auth/login", json={"email": email, "password": "secure123"}
    )
    assert response.status_code == 200
    return {"Authorization": "Bearer " + response.json()["access_token"]}


async def test_register_login_profile(client):
    http, _ = client
    user = await register(http)
    assert user["role"] == "USER"
    assert "hashed_password" not in user
    headers = await login(http)
    response = await http.get("/auth/profile", headers=headers)
    assert response.status_code == 200
    assert response.json()["id"] == user["id"]


async def test_task_crud(client):
    http, _ = client
    await register(http)
    headers = await login(http)
    created = await http.post("/tasks", json={"title": "Test task"}, headers=headers)
    assert created.status_code == 200
    task_id = created.json()["id"]
    path = f"/tasks/{task_id}"
    assert (await http.get(path, headers=headers)).json()["title"] == "Test task"
    updated = await http.put(path, json={"status": "done"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"
    assert (await http.delete(path, headers=headers)).status_code == 204
    assert (await http.get(path, headers=headers)).status_code == 404


async def test_owner_isolation(client):
    http, _ = client
    await register(http)
    owner = await login(http)
    await register(http, "other@example.com")
    other = await login(http, "other@example.com")
    task = await http.post("/tasks", json={"title": "Private"}, headers=owner)
    path = f"/tasks/{task.json()['id']}"
    assert (await http.get("/tasks", headers=other)).json() == []
    assert (await http.get(path, headers=other)).status_code == 404
    assert (await http.put(path, json={"title": "Changed"}, headers=other)).status_code == 404
    assert (await http.delete(path, headers=other)).status_code == 404


async def test_admin_permissions(client):
    from src.models.user import User

    http, factory = client
    admin = await register(http, "admin@example.com")
    user = await register(http)
    headers = await login(http)
    assert (await http.get("/admin/users", headers=headers)).status_code == 403
    assert (await http.put(
        f"/admin/users/{user['id']}/role", json={"role": "ADMIN"}, headers=headers
    )).status_code == 403
    async with factory() as session:
        record = await session.get(User, admin["id"])
        record.role = "ADMIN"
        await session.commit()
    admin_headers = await login(http, "admin@example.com")
    assert len((await http.get("/admin/users", headers=admin_headers)).json()) == 2
    task = await http.post("/tasks", json={"title": "User task"}, headers=headers)
    path = f"/tasks/{task.json()['id']}"
    assert (await http.get(path, headers=admin_headers)).status_code == 200
    assert (await http.put(path, json={"status": "done"}, headers=admin_headers)).status_code == 200
    assert (await http.delete(path, headers=admin_headers)).status_code == 204
    response = await http.put(
        f"/admin/users/{user['id']}/role", json={"role": "ADMIN"}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["role"] == "ADMIN"
    assert (await http.get("/admin/users", headers=headers)).status_code == 200


async def test_authentication_errors(client):
    http, _ = client
    await register(http)
    duplicate = await http.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "secure123", "name": "Duplicate"},
    )
    assert duplicate.status_code == 409
    wrong = await http.post(
        "/auth/login", json={"email": "user@example.com", "password": "wrong123"}
    )
    assert wrong.status_code == 401
    assert (await http.get("/tasks")).status_code == 401
    assert (await http.get("/tasks", headers={"Authorization": "Bearer invalid"})).status_code == 401


async def test_validation_and_filters(client):
    http, _ = client
    await register(http)
    headers = await login(http)
    assert (await http.post("/tasks", json={"title": ""}, headers=headers)).status_code == 422
    assert (await http.post(
        "/tasks", json={"title": "Invalid", "user_id": 99}, headers=headers
    )).status_code == 422
    for priority in ("low", "high", "high"):
        response = await http.post(
            "/tasks", json={"title": priority, "priority": priority}, headers=headers
        )
        assert response.status_code == 200
    result = await http.get("/tasks?priority=high&limit=1&offset=1", headers=headers)
    assert result.status_code == 200
    assert len(result.json()) == 1
    assert result.json()[0]["priority"] == "high"
    assert (await http.get("/tasks?limit=0", headers=headers)).status_code == 422
