from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import Date, and_, cast, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from models.refresh_token import RefreshToken
from models.user import User


async def create(
    db: AsyncSession,
    user_id: UUID,
    token_hash: str,
    jti: str,
    expires_at: datetime,
):
    refresh_token = RefreshToken(
        user_id=user_id,
        token_hash=token_hash,
        jti=jti,
        expires_at=expires_at,
    )

    db.add(refresh_token)

    return refresh_token


async def get_by_token_hash(
    db: AsyncSession,
    token_hash: str,
    for_update: bool = False,
):
    statement = select(RefreshToken).where(RefreshToken.token_hash == token_hash)

    if for_update:
        statement = statement.with_for_update()

    result = await db.execute(statement)

    return result.scalar_one_or_none()


def revoke(
    refresh_token: RefreshToken,
    replaced_by_token_id: UUID | None = None,
    revoked_at: datetime | None = None,
):
    refresh_token.revoked_at = revoked_at or datetime.now(UTC)
    refresh_token.replaced_by_token_id = replaced_by_token_id

    return refresh_token


async def revoke_all_active_for_user(
    db: AsyncSession,
    user_id: UUID,
    revoked_at: datetime | None = None,
):
    revoked_at = revoked_at or datetime.now(UTC)

    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > func.now(),
        )
        .values(revoked_at=revoked_at)
    )


async def is_session_open(db: AsyncSession, jti: str | None) -> bool:
    """Whether the sign-in behind an access token still counts.

    A refresh token that was just swapped for a new one gets another minute, because
    requests sent before the swap can still be on their way.
    """
    a_minute_ago = datetime.now(UTC) - timedelta(minutes=1)
    result = await db.execute(
        select(RefreshToken.id).where(
            RefreshToken.jti == jti,
            or_(
                RefreshToken.revoked_at.is_(None),
                and_(
                    RefreshToken.replaced_by_token_id.is_not(None),
                    RefreshToken.revoked_at > a_minute_ago,
                ),
            ),
        )
    )
    return result.first() is not None


async def count_sign_ins_by_day(
    db: AsyncSession, first_day: date, time_zone: str
) -> dict[date, int]:
    """Sign-ins per day since `first_day`, using the calendar in `time_zone`.

    Staying signed in replaces the old token with a new one. Those aren't sign-ins.
    """
    previous = aliased(RefreshToken)
    day = cast(func.timezone(time_zone, RefreshToken.created_at), Date).label("day")
    result = await db.execute(
        select(day, func.count())
        .where(day >= first_day, ~exists().where(previous.replaced_by_token_id == RefreshToken.id))
        .group_by("day")
    )
    return dict(result.all())


async def list_signed_in_users(db: AsyncSession, limit: int) -> list[tuple[User, datetime]]:
    """Signed-in users and when they were last active, most recent first."""
    last_active = func.max(RefreshToken.created_at)
    result = await db.execute(
        select(User, last_active)
        .join(RefreshToken, RefreshToken.user_id == User.id)
        .where(RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > func.now())
        .group_by(User.id)
        .order_by(last_active.desc(), User.email)
        .limit(limit)
    )
    return list(result.all())
