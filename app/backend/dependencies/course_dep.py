"""Guards for addresses inside a course. The rule itself is in services/course_access.py."""

from uuid import UUID

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db.session import get_db
from dependencies.auth_dep import get_current_user, require_staff
from models.user import User
from services import course_access


async def require_course_member(
    course_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> User:
    await course_access.ensure_course_member(db, user, course_id)
    return user


async def require_exam_staff(
    exam_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_staff),
) -> User:
    await course_access.ensure_exam_staff(db, user, exam_id)
    return user


async def require_scan_staff(
    scan_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_staff),
) -> User:
    await course_access.ensure_scan_staff(db, user, scan_id)
    return user


async def require_answer_key_staff(
    answer_key_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_staff),
) -> User:
    await course_access.ensure_answer_key_staff(db, user, answer_key_id)
    return user


async def require_marking_staff(
    marking_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_staff),
) -> User:
    await course_access.ensure_marking_staff(db, user, marking_id)
    return user
