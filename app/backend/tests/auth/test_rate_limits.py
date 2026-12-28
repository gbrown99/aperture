import pytest

pytestmark = pytest.mark.db


async def test_register_rate_limit_is_per_ip(register_user):
    for index in range(60):
        response = await register_user(email=f"user-{index}@example.com")
        assert response.status_code == 200

    response = await register_user(email="user-60@example.com")

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


async def test_login_rate_limit_is_per_email(register_user, login_user):
    await register_user()

    for _ in range(5):
        response = await login_user(password="WrongPassword123!")
        assert response.status_code == 401

    response = await login_user(password="WrongPassword123!")

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


async def test_signing_in_with_the_right_password_is_never_limited(create_user, login_user):
    # More people than one address may get wrong, each signing in more often than one email may.
    for index in range(12):
        await create_user(email=f"student-{index}@example.com")
    for _ in range(6):
        for index in range(12):
            response = await login_user(email=f"student-{index}@example.com")
            assert response.status_code == 200


async def test_the_right_password_clears_earlier_mistakes(create_user, login_user):
    await create_user()
    for _ in range(2):
        for _ in range(4):
            assert (await login_user(password="WrongPassword123!")).status_code == 401
        assert (await login_user()).status_code == 200


async def test_login_rate_limit_is_per_ip(login_user):
    for index in range(60):
        response = await login_user(email=f"missing-{index}@example.com")
        assert response.status_code == 401

    response = await login_user(email="missing-60@example.com")

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


async def test_refresh_rate_limit_is_per_ip(client):
    for index in range(600):
        response = await client.post(
            "/api/auth/refresh",
            json={"refresh_token": f"not-a-refresh-token-{index}"},
        )
        assert response.status_code == 401

    response = await client.post(
        "/api/auth/refresh",
        json={"refresh_token": "not-a-refresh-token-600"},
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"


async def test_password_reset_request_rate_limit_is_per_email(client):
    for _ in range(3):
        response = await client.post(
            "/api/auth/password-reset/request",
            json={"email": "alice@example.com"},
        )
        assert response.status_code == 202

    response = await client.post(
        "/api/auth/password-reset/request",
        json={"email": "alice@example.com"},
    )

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limited"
