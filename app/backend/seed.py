#!/usr/bin/env python3
"""Fills the development database with a small made-up school (the data is in seed_data.py).

The sample exams are printed, filled in, "scanned" and uploaded, then read and graded by
the same code as a real upload. That needs PostgreSQL, the scan reader and Garage, and
`make dev-seed` starts all three. Running it again only adds what's missing.
"""

import asyncio
import calendar
import string
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pymupdf
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

import db.base  # noqa: F401 - registers every SQLAlchemy model
from core.security import hash_password
from core.settings import settings
from db.session import AsyncSessionLocal
from dependencies.storage_dep import get_storage_repo
from models.course import Course
from models.enrolment import Enrolment
from models.exam import Exam
from models.exam_grade import ExamGrade
from models.exam_template import ExamTemplate
from models.grade_audit_entry import GradeAuditEntry
from models.retention_policy import RetentionPolicy, RetentionPolicySource
from models.review_request import ReviewRequest
from models.review_request_audit_entry import ReviewRequestAuditEntry
from models.scan import Scan
from models.user import AccountStatus, User
from repositories import course_roster_entries
from repositories.exam_answer_keys import get_answer_key_by_version
from repositories.exam_grades import list_grades_by_exam
from repositories.omr_templates import get_omr_template_by_id
from repositories.review_requests import list_by_grade
from schemas.course_schema import AddStudentRequest
from schemas.exam_answer_keys import AnswerKeyItem, CreateExamAnswerKeyRequest, GradingType
from schemas.retention_policy import (
    DEFAULT_EXAM_RECORD_RETENTION_MONTHS,
    DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS,
)
from seed_data import (
    COURSES,
    DEFAULT_PASSWORD,
    EXAM_TEMPLATES,
    REGRADE_REQUESTS,
    SCALE_COURSE,
    SCALE_EXAM_TEMPLATES,
    SCALE_USERS,
    USERS,
    Sheet,
    correct_choice,
)
from services.academic_terms import resolve_imported_term
from services.course import add_student_to_course
from services.exam import release_exam
from services.exam_answer_keys import create_new_answer_key
from services.exam_generator import (
    build_exam_header,
    finalize_exam_template,
    generate_template_pdf,
    render_filled_scan_pdf,
)
from services.scan_processing import run_pdf_batch_pipeline
from services.scan_simulation import render_scanner_like_pdf

NOW = datetime.now(UTC)
PAGES_PER_SHEET = 2


@dataclass
class SeededExam:
    data: dict
    exam: Exam
    course: Course
    template: ExamTemplate


# ---------------------------------------------------------------------------
# People, courses and exams
# ---------------------------------------------------------------------------


async def seed_users(session: AsyncSession) -> dict[str, User]:
    """Creates the missing accounts and returns everyone by email address."""
    people = [*USERS, *SCALE_USERS]
    emails = [person["email"] for person in people]
    found = await session.scalars(select(User).where(User.email.in_(emails)))
    users = {user.email: user for user in found}

    # Hashing is slow on purpose, and they all have the same password.
    password_hash = hash_password(DEFAULT_PASSWORD)
    for person in people:
        if person["email"] not in users:
            user = User(
                **{**person, "role": person["role"].value},
                password_hash=password_hash,
                status=AccountStatus.ACTIVE.value,
            )
            session.add(user)
            users[user.email] = user
    await session.flush()
    return users


async def get_or_create_retention_policy(session: AsyncSession, owner: User) -> RetentionPolicy:
    policy = await session.scalar(
        select(RetentionPolicy).where(RetentionPolicy.owner_user_id == owner.id)
    )
    if policy is None:
        policy = RetentionPolicy(
            owner_user_id=owner.id,
            scanned_image_retention_months=DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS,
            exam_record_retention_months=DEFAULT_EXAM_RECORD_RETENTION_MONTHS,
            retain_anonymized_analytics=True,
            source=RetentionPolicySource.INSTITUTION_DEFAULT.value,
        )
        session.add(policy)
        await session.flush()
    return policy


async def get_or_create_exam_template(
    session: AsyncSession, data: dict, owner: User
) -> ExamTemplate:
    template = await session.scalar(
        select(ExamTemplate).where(
            ExamTemplate.name == data["name"], ExamTemplate.created_by == owner.id
        )
    )
    if template is None:
        template = ExamTemplate(
            **data, created_by=owner.id, total_questions=len(data["question_config"]), version=1
        )
        session.add(template)
        await session.flush()
    return template


def current_term() -> tuple[str, int]:
    """The term that's running today, and the year its academic year started in."""
    if NOW.month >= 9:
        return "Fall Term", NOW.year
    return ("Winter Term" if NOW.month <= 4 else "Summer Term"), NOW.year - 1


async def get_or_create_course(session: AsyncSession, data: dict, owner: User) -> Course:
    term_name, start_year = current_term()
    years_ago = data.get("years_ago", 0)
    query = select(Course).where(Course.name == data["name"], Course.created_by == owner.id)
    if years_ago:
        query = query.where(Course.academic_year_start == start_year - years_ago)
    else:
        query = query.where(Course.archived_at.is_(None))
    course = await session.scalar(query.order_by(Course.created_at).limit(1))
    if course is None:
        term = await resolve_imported_term(session, owner, term_name)
        course = Course(
            name=data["name"],
            academic_term_id=term.id,
            academic_term=term,
            academic_year_start=start_year - years_ago,
            created_by=owner.id,
        )
        session.add(course)
        await session.flush()
    return course


async def enrol(session: AsyncSession, course: Course, data: dict, users: dict[str, User]) -> None:
    owner = users[data["professors"][0]]
    enrolled = set(
        await session.scalars(select(Enrolment.user_id).where(Enrolment.course_id == course.id))
    )
    for email in data["professors"]:
        if users[email].id not in enrolled:
            session.add(
                Enrolment(user_id=users[email].id, course_id=course.id, role=users[email].role)
            )
    for email in data["students"]:
        student = users[email]
        if await course_roster_entries.get_by_course_and_email(session, course.id, email):
            continue
        await add_student_to_course(
            session,
            course.id,
            AddStudentRequest(
                email=student.email,
                first_name=student.first_name,
                last_name=student.last_name,
                student_number=student.student_number,
            ),
            requesting_user=owner,
        )


async def get_or_create_exam(
    session: AsyncSession, data: dict, course: Course, owner: User, template: ExamTemplate
) -> Exam:
    exam = await session.scalar(
        select(Exam).where(Exam.course_id == course.id, Exam.name == data["name"])
    )
    if exam is None:
        # 9:00 on a weekday.
        start = NOW.replace(hour=9, minute=0, second=0, microsecond=0)
        start += timedelta(days=data["starts_in_days"])
        start -= timedelta(days=max(0, start.weekday() - 4))
        exam = Exam(
            name=data["name"],
            description=data["description"],
            course_id=course.id,
            created_by=owner.id,
            exam_template_id=template.id,
            role="student",
            start_time=start,
            end_time=start + timedelta(hours=data["hours"]),
        )
        session.add(exam)
        await session.flush()
    return exam


async def seed_answer_keys(session: AsyncSession, exam: Exam, template: ExamTemplate) -> None:
    """Adds one key per version. A template with a single version has a key without a letter."""
    versions = [None] if template.n_versions == 1 else string.ascii_uppercase[: template.n_versions]
    for version in versions:
        if await get_answer_key_by_version(session, exam.id, template.id, version):
            continue
        answer_key = {
            number: AnswerKeyItem(
                grading_type=GradingType.SINGLE,
                correct_choices=[correct_choice(int(number), version or "A", config["choices"])],
                points=1.0,
            )
            for number, config in template.question_config.items()
        }
        await create_new_answer_key(
            session,
            exam.id,
            CreateExamAnswerKeyRequest(
                exam_template_id=template.id, exam_version=version, answer_key=answer_key
            ),
            requesting_user_id=exam.created_by,
        )


async def register_template(session: AsyncSession, template: ExamTemplate) -> None:
    """Prints the sheet and tells the scan reader about it, like the site's Register button."""
    if template.omr_template_id:
        registered = await get_omr_template_by_id(session, template.omr_template_id)
        if registered and registered.preprocess_template_id and registered.mark_template_id:
            return
    storage = get_storage_repo()
    await generate_template_pdf(session, storage, template.id, template.created_by)
    await finalize_exam_template(session, storage, template.id, template.created_by)


# ---------------------------------------------------------------------------
# Scans and grades
# ---------------------------------------------------------------------------


def fill_in(sheet: Sheet, student: User, item: SeededExam) -> bytes:
    answers = {
        number: list(
            sheet.wrong.get(int(number))
            or correct_choice(int(number), sheet.version, config["choices"])
        )
        for number, config in item.template.question_config.items()
    }
    return render_filled_scan_pdf(
        item.template,
        version=sheet.version if sheet.fill_version else "",
        student_id=student.student_number if sheet.fill_student_number else "",
        first_name=student.first_name,
        last_name=student.last_name,
        answers=answers,
        header=build_exam_header(item.exam, item.course),
    )


def scan_pile(item: SeededExam, users: dict[str, User]) -> bytes:
    """All of the exam's filled-in sheets as one PDF that looks like it was scanned."""
    with pymupdf.open() as pile:
        for sheet in item.data["sheets"]:
            if sheet.student is None:
                for _ in range(PAGES_PER_SHEET):
                    pile.new_page()
                continue
            with pymupdf.open(stream=fill_in(sheet, users[sheet.student], item)) as pages:
                pile.insert_pdf(pages)
        return render_scanner_like_pdf(pile.tobytes())


async def scan_sheets(session: AsyncSession, item: SeededExam, users: dict[str, User]) -> bool:
    """Uploads the exam's sheets and waits until they've been read and graded."""
    path = f"seed/{item.exam.id}/scans.pdf"
    if not item.data["sheets"] or await session.scalar(select(Scan.id).where(Scan.path == path)):
        return False

    storage = get_storage_repo()
    storage.upload_file(scan_pile(item, users), path)
    scan = Scan(
        exam_id=item.exam.id,
        exam_template_id=item.template.id,
        uploader_user_id=item.exam.created_by,
        path=path,
        page_count=PAGES_PER_SHEET,
        batch_id=uuid.uuid4(),
        batch_index=1,
    )
    session.add(scan)
    # The pipeline opens its own session, so it can only see what's committed.
    await session.commit()
    await run_pdf_batch_pipeline(path, scan.id, storage)
    return True


async def seed_regrade_requests(
    session: AsyncSession, exam: Exam, users: dict[str, User], staff: User
) -> int:
    """Adds re-grade requests from the past week, including a few that were answered."""
    grades = {grade.student_id: grade for grade in await list_grades_by_exam(session, exam.id)}
    created = 0
    for request in REGRADE_REQUESTS:
        grade = grades[users[request.student].id]
        if await list_by_grade(session, grade.id):
            continue
        before = grade.question_results[request.question]
        created_at = NOW - timedelta(days=request.days_ago)
        resolved_at = None if request.status == "pending" else created_at + timedelta(hours=6)
        accepted = request.status == "resolved"
        review = ReviewRequest(
            id=uuid.uuid4(),
            exam_grade_id=grade.id,
            student_id=grade.student_id,
            question_number=request.question,
            student_comment=request.comment,
            status=request.status,
            instructor_response=request.response,
            current_score=before["score"],
            proposed_score=before["max_score"] if accepted else None,
            proposed_correct=True if accepted else None,
            created_at=created_at,
            resolved_at=resolved_at,
        )
        session.add(review)
        created += 1
        if request.status == "pending":
            continue

        changes = {
            "status": {"before": "pending", "after": request.status},
            "instructor_response": {"before": None, "after": request.response},
        }
        if accepted:
            changes["proposed_correct"] = {"before": None, "after": True}
            session.add(correct_grade(grade, request.question, staff, resolved_at))
        session.add(
            ReviewRequestAuditEntry(
                review_request_id=review.id,
                actor_user_id=staff.id,
                event_type=request.status,
                changes=changes,
                created_at=resolved_at,
            )
        )
    return created


def correct_grade(grade: ExamGrade, question: str, staff: User, when: datetime) -> GradeAuditEntry:
    """Gives the student the mark for a question and returns the history entry for it."""
    before, total_before = grade.question_results[question], grade.total_score
    after = {**before, "correct": True, "score": before["max_score"], "ambiguous": False}
    grade.question_results = {**grade.question_results, question: after}
    grade.total_score = round(sum(r["score"] for r in grade.question_results.values()), 4)
    return GradeAuditEntry(
        exam_grade_id=grade.id,
        actor_user_id=staff.id,
        event_type="manual_correction",
        previous_total_score=total_before,
        new_total_score=grade.total_score,
        changes={
            "questions": {question: {"before": before, "after": after}},
            "total_score": {"before": total_before, "after": grade.total_score},
            "source": {"before": None, "after": "review_request_resolution"},
        },
        created_at=when,
    )


def archive_course(course: Course, days_ago: int, policy: RetentionPolicy) -> None:
    course.archived_at = NOW - timedelta(days=days_ago)
    course.archived_by_user_id = course.created_by
    course.retention_policy_id = policy.id
    course.retention_policy_snapshot = {
        "scanned_image_retention_months": policy.scanned_image_retention_months,
        "exam_record_retention_months": policy.exam_record_retention_months,
        "retain_anonymized_analytics": policy.retain_anonymized_analytics,
        "source": policy.source,
    }
    course.scanned_images_retention_until = add_months(
        course.archived_at, policy.scanned_image_retention_months
    )
    course.exam_records_retention_until = add_months(
        course.archived_at, policy.exam_record_retention_months
    )


def add_months(value: datetime, months: int) -> datetime:
    years, month = divmod(value.month - 1 + months, 12)
    year = value.year + years
    day = min(value.day, calendar.monthrange(year, month + 1)[1])
    return value.replace(year=year, month=month + 1, day=day)


# ---------------------------------------------------------------------------


async def seed(session: AsyncSession) -> None:
    users = await seed_users(session)
    print(f"{len(users)} accounts")

    professor = users["test.prof@example.com"]
    policy = await get_or_create_retention_policy(session, professor)
    templates = {
        data["name"]: await get_or_create_exam_template(session, data, professor)
        for data in EXAM_TEMPLATES + SCALE_EXAM_TEMPLATES
    }

    exams: list[SeededExam] = []
    to_archive: list[tuple[Course, int]] = []
    for data in [*COURSES, SCALE_COURSE]:
        course = await get_or_create_course(session, data, professor)
        if course.retention_processed_at is not None:
            continue  # its student records were deleted on schedule, so they stay deleted
        await enrol(session, course, data, users)
        for exam_data in data["exams"]:
            template = templates[exam_data["template"]]
            exam = await get_or_create_exam(session, exam_data, course, professor, template)
            exams.append(SeededExam(exam_data, exam, course, template))
        if "archived_days_ago" in data and course.archived_at is None:
            to_archive.append((course, data["archived_days_ago"]))
        print(f"{course.name}: {len(data['students'])} students, {len(data['exams'])} exams")

    for item in exams:
        if item.data["answer_key"]:
            await seed_answer_keys(session, item.exam, item.template)
    for template in templates.values():
        await register_template(session, template)
        print(f"Registered the sheet for {template.name}")

    for item in exams:
        if await scan_sheets(session, item, users):
            print(f"Scanned {len(item.data['sheets'])} sheets for {item.exam.name}")
        if item.data["released"]:
            if not item.exam.released:
                await release_exam(session, item.exam.id, professor)
            count = await seed_regrade_requests(session, item.exam, users, professor)
            print(f"{item.exam.name} is released, with {count} new re-grade requests")

    for course, days_ago in to_archive:
        archive_course(course, days_ago, policy)
    await session.commit()


async def main() -> None:
    # Adding a student normally emails them. Without a key, nothing can be sent.
    settings.resend_api_key = None
    async with AsyncSessionLocal() as session:
        await seed(session)
    print(f"""
Done. Everyone's password is {DEFAULT_PASSWORD}

  admin@example.com          administrator
  test.prof@example.com      professor with courses, scans and results
  empty.prof@example.com     professor with nothing yet
  test.coprof@example.com    professor added to someone else's course
  taylor.morgan@example.com  student with a released result
  dana.whitlock@example.com  student with a released result and a re-grade request
""")


if __name__ == "__main__":
    asyncio.run(main())
