from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import update

from core.tokens import hash_token
from models.refresh_token import RefreshToken
from models.user import UserRole

pytestmark = pytest.mark.db


async def _activity(client, headers, time_zone="UTC"):
    response = await client.get(
        "/api/admin/activity", params={"time_zone": time_zone}, headers=headers
    )
    assert response.status_code == 200, response.json()
    return response.json()


async def _signed_in_at(db_session, login_response, when: datetime) -> None:
    await db_session.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == hash_token(login_response.json()["refresh_token"]))
        .values(created_at=when)
    )
    await db_session.commit()


async def test_admin_activity_requires_admin(client, register_user, auth_headers):
    registered = await register_user()

    response = await client.get(
        "/api/admin/activity", headers=auth_headers(registered.json()["access_token"])
    )

    assert response.status_code == 403


async def test_admin_activity_counts_sign_ins_on_the_browsers_calendar(
    client, db_session, admin_headers, create_user, login_user
):
    await create_user(email="student@example.com", role=UserRole.STUDENT)
    zone = ZoneInfo("Pacific/Auckland")
    midnight = datetime.now(zone).replace(hour=0, minute=0, second=0, microsecond=0)
    # Half an hour either side of midnight in Auckland, which is one day in UTC.
    yesterday = await login_user(email="student@example.com")
    await _signed_in_at(db_session, yesterday, midnight - timedelta(minutes=30))
    today = await login_user(email="student@example.com")
    await _signed_in_at(db_session, today, midnight + timedelta(minutes=30))
    too_old = await login_user(email="student@example.com")
    await _signed_in_at(db_session, too_old, midnight - timedelta(days=7))

    body = await _activity(client, await admin_headers(), "Pacific/Auckland")

    assert [day["count"] for day in body["sign_ins"]] == [0, 0, 0, 0, 0, 1, 2]
    assert body["sign_ins"][-1]["day"] == midnight.date().isoformat()


async def test_staying_signed_in_is_not_another_sign_in(client, admin_headers, login_user):
    headers = await admin_headers()
    login = await login_user(email="admin@example.com")
    renewed = await client.post(
        "/api/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
    )
    assert renewed.status_code == 200

    body = await _activity(client, headers)

    assert body["sign_ins"][-1]["count"] == 2


async def test_admin_activity_lists_who_is_signed_in(
    client, db_session, admin_headers, create_user, login_user
):
    await create_user(email="here@example.com", role=UserRole.STUDENT)
    await create_user(email="gone@example.com", role=UserRole.STUDENT)
    here = await login_user(email="here@example.com")
    gone = await login_user(email="gone@example.com")
    await client.post("/api/auth/logout", json={"refresh_token": gone.json()["refresh_token"]})
    headers = await admin_headers()
    await _signed_in_at(db_session, here, datetime.now(ZoneInfo("UTC")) - timedelta(hours=1))

    body = await _activity(client, headers)

    assert [user["email"] for user in body["signed_in"]] == [
        "admin@example.com",
        "here@example.com",
    ]


async def test_admin_activity_rejects_an_unknown_time_zone(client, admin_headers):
    response = await client.get(
        "/api/admin/activity",
        params={"time_zone": "Mars/Olympus_Mons"},
        headers=await admin_headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "unknown_time_zone"
