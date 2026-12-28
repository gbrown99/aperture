"""Who may work with what's inside a course: its owner, its co-professors and admins.

Being a professor isn't enough. Professors who don't teach the course are strangers to it.
"""

from uuid import UUID

from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from errors.exceptions import ForbiddenError
from models.exam import Exam
from models.exam_answer_key import ExamAnswerKey
from models.omr_marking import OMRMarking
from models.scan import Scan
from models.user import User, UserRole
from repositories import courses


async def is_course_staff(db: AsyncSession, user: User, course_id: UUID) -> bool:
    if user.role_enum == UserRole.ADMIN:
        return True
    if user.role_enum != UserRole.PROFESSOR:
        return False

    course = await courses.get_by_id(db, course_id)
    if course and course.created_by == user.id:
        return True
    return await courses.get_staff_enrolment(db, course_id, user.id) is not None


async def ensure_course_member(db: AsyncSession, user: User, course_id: UUID) -> None:
    """Staff, or a student who takes the course."""
    if await is_course_staff(db, user, course_id):
        return
    if not await courses.get_enrolment(db, course_id, user.id):
        raise _forbidden()


async def ensure_exam_staff(db: AsyncSession, user: User, exam_id: UUID) -> None:
    await _ensure_staff(db, user, select(Exam.course_id).where(Exam.id == exam_id))


async def ensure_scan_staff(db: AsyncSession, user: User, scan_id: UUID) -> None:
    course = select(Exam.course_id).join(Scan, Scan.exam_id == Exam.id)
    await _ensure_staff(db, user, course.where(Scan.id == scan_id))


async def ensure_answer_key_staff(db: AsyncSession, user: User, answer_key_id: UUID) -> None:
    course = select(Exam.course_id).join(ExamAnswerKey, ExamAnswerKey.exam_id == Exam.id)
    await _ensure_staff(db, user, course.where(ExamAnswerKey.id == answer_key_id))


async def ensure_marking_staff(db: AsyncSession, user: User, marking_id: UUID) -> None:
    course = (
        select(Exam.course_id)
        .join(Scan, Scan.exam_id == Exam.id)
        .join(OMRMarking, OMRMarking.scan_id == Scan.id)
    )
    await _ensure_staff(db, user, course.where(OMRMarking.id == marking_id))


async def _ensure_staff(db: AsyncSession, user: User, find_course: Select) -> None:
    course_id = await db.scalar(find_course)
    # If there's no such exam or scan, the caller says so.
    if course_id is not None and not await is_course_staff(db, user, course_id):
        raise _forbidden()


def _forbidden() -> ForbiddenError:
    return ForbiddenError("Insufficient permissions", code="insufficient_permissions")
