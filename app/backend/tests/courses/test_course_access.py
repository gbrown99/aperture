"""Professors are strangers to the courses they don't teach."""

import re
import uuid
from types import SimpleNamespace

import pytest
import pytest_asyncio

from main import app
from models.course_roster_entry import CourseRosterEntry
from models.enrolment import Enrolment
from models.review_request import ReviewRequest
from models.user import UserRole
from tests.exams.test_grading_router import _seed

pytestmark = pytest.mark.db

_SOME_ID = str(uuid.uuid4())

# These addresses check what was sent before they check who sent it.
_BODIES = {
    "post /api/courses/{course_id}/comparisons": {"json": {"comparison_course_id": _SOME_ID}},
    "patch /api/courses/{course_id}/comparisons/{comparison_id}": {
        "json": {"mappings": [{"base_exam_id": _SOME_ID, "comparison_exam_id": None}]}
    },
    "post /api/courses/{course_id}/students": {
        "json": {
            "email": "new@example.com",
            "first_name": "New",
            "last_name": "Student",
            "student_number": "12345678",
        }
    },
    "post /api/courses/{course_id}/students/upload-csv": {
        "files": {"file": ("class.csv", b"email,first_name,last_name,student_number")}
    },
    "post /api/exams/{exam_id}/answer-keys": {
        "json": {
            "exam_template_id": _SOME_ID,
            "answer_key": {
                "1": {"grading_type": "single", "correct_choices": ["A"], "points": 1.0}
            },
        }
    },
    "post /api/exams/{exam_id}/answer-keys/extract-scan": {
        "data": {"question_count": "1"},
        "files": {"files": ("key.pdf", b"%PDF-1.4", "application/pdf")},
    },
    "patch /api/grades/{grade_id}": {"json": {"resolve_flag": True}},
    "post /api/grades/{grade_id}/review-requests": {
        "json": {"question_numbers": ["1"], "student_comment": "Please check"}
    },
    "patch /api/review-requests/{review_request_id}": {
        "json": {"status": "resolved", "instructor_response": "Fixed"}
    },
    "put /api/canvas/exams/{exam_id}/canvas-assignment": {"json": {"assignment_id": "1"}},
}


@pytest.fixture
def sign_in(create_user, login_user):
    async def _sign_in(email: str, role: UserRole = UserRole.PROFESSOR):
        user = await create_user(email=email, role=role)
        token = (await login_user(email=email)).json()["access_token"]
        return user, {"Authorization": f"Bearer {token}"}

    return _sign_in


@pytest_asyncio.fixture
async def graded(client, sign_in, create_user, db_session):
    """An exam with a scan, an answer key, a student's grade and a re-grade request."""
    owner, headers = await sign_in("owner@example.com")
    student = await create_user(email="student@example.com", role=UserRole.STUDENT)
    marking, answer_key, exam = await _seed(db_session, owner.id)
    db_session.add(Enrolment(course_id=exam.course_id, user_id=student.id, role="student"))
    grade = await client.post(f"/api/markings/{marking.id}/grade", headers=headers)
    grade_id = uuid.UUID(grade.json()["id"])
    request = ReviewRequest(
        exam_grade_id=grade_id, student_id=student.id, question_number="1", status="pending"
    )
    db_session.add(request)
    await db_session.flush()

    ids = {
        "course_id": exam.course_id,
        "exam_id": exam.id,
        "scan_id": marking.scan_id,
        "marking_id": marking.id,
        "answer_key_id": answer_key.id,
        "grade_id": grade_id,
        "review_request_id": request.id,
    }
    return SimpleNamespace(owner=owner, headers=headers, exam=exam, grade_id=grade_id, ids=ids)


async def test_every_address_inside_a_course_turns_a_stranger_away(client, sign_in, graded):
    _, stranger = await sign_in("stranger@example.com")
    checked = 0

    # This finds new addresses by itself, so nobody has to remember to add them here.
    for path, methods in app.openapi()["paths"].items():
        # In these, the number is the course's id in Canvas.
        if path.startswith("/api/canvas/courses/"):
            continue
        names = re.findall(r"{(\w+)}", path)
        if not graded.ids.keys() & set(names):
            continue
        url = path
        for name in names:
            other = "1" if name in ("page_index", "question_number") else _SOME_ID
            url = url.replace(f"{{{name}}}", str(graded.ids.get(name, other)))

        for method in methods:
            empty = {} if method in ("get", "delete") else {"json": {}}
            body = _BODIES.get(f"{method} {path}", empty)
            response = await client.request(method.upper(), url, headers=stranger, **body)
            checked += 1

            # The list of grades holds only your own, so a stranger's is empty.
            if path == "/api/exams/{exam_id}/grades":
                assert response.json() == []
                continue
            # "Not found" is the answer where the made-up part of the address comes first.
            allowed = (403, 404) if "/canvas/" in path or "comparisons" in path else (403,)
            assert response.status_code in allowed, f"{method} {path}: {response.text[:200]}"

    assert checked > 50


@pytest.mark.parametrize(
    ("address", "body"),
    [
        ("initiate", {"json": {"filename": "a.pdf", "total_chunks": 1}}),
        (
            "finalize-pdf",
            {
                "json": {
                    "upload_id": "1",
                    "storage_path": "a.pdf",
                    "parts": [{"PartNumber": 1, "ETag": "1"}],
                }
            },
        ),
        ("pdf", {"data": {}, "files": {"file": ("a.pdf", b"%PDF-1.4", "application/pdf")}}),
    ],
)
async def test_a_stranger_cannot_upload_scans(client, sign_in, graded, address, body):
    _, stranger = await sign_in("stranger@example.com")
    ids = {"exam_id": str(graded.exam.id), "exam_template_id": str(graded.exam.exam_template_id)}
    kind = "json" if "json" in body else "data"

    response = await client.post(
        f"/api/scans/{address}", headers=stranger, **{**body, kind: {**body[kind], **ids}}
    )

    assert response.status_code == 403, response.text


async def test_a_co_professor_gets_in(client, sign_in, graded, db_session):
    helper, headers = await sign_in("helper@example.com")
    course_id, exam_id = graded.exam.course_id, graded.exam.id
    db_session.add(Enrolment(course_id=course_id, user_id=helper.id, role="professor"))
    await db_session.flush()

    for address in (
        f"exams/{exam_id}",
        f"exams/{exam_id}/grades",
        f"exams/{exam_id}/answer-keys",
        f"exams/course/{course_id}",
        f"scans/exam/{exam_id}",
        f"grades/{graded.grade_id}",
        f"grades/{graded.grade_id}/history",
    ):
        response = await client.get(f"/api/{address}", headers=headers)
        assert response.status_code == 200, address
        assert response.json()


async def test_a_professor_taking_a_course_only_gets_their_own_released_grade(
    client, sign_in, graded, db_session
):
    taker, headers = await sign_in("taker@example.com")
    db_session.add(Enrolment(course_id=graded.exam.course_id, user_id=taker.id, role="student"))
    await db_session.flush()
    address = f"/api/grades/{graded.grade_id}"
    everyone = f"/api/exams/{graded.exam.id}/grades"

    assert (await client.get(address, headers=headers)).status_code == 403
    assert (await client.get(everyone, headers=headers)).json() == []

    await client.patch(address, headers=graded.headers, json={"student_id": str(taker.id)})
    assert (await client.get(address, headers=headers)).status_code == 403

    graded.exam.released = True
    await db_session.flush()
    own = await client.get(address, headers=headers)
    assert own.status_code == 200
    assert all(not q["correct_answers"] for q in own.json()["question_results"].values())
    assert (
        await client.get(f"/api/scans/exam/{graded.exam.id}", headers=headers)
    ).status_code == 403


async def test_a_student_in_another_course_cannot_be_promoted(
    client, sign_in, graded, create_user, db_session
):
    student = await create_user(email="busy@example.com", role=UserRole.STUDENT)
    _, _, elsewhere = await _seed(db_session, graded.owner.id)
    entry = CourseRosterEntry(
        course_id=graded.exam.course_id,
        user_id=student.id,
        email=student.email,
        first_name="Busy",
        last_name="Student",
        source="manual",
    )
    db_session.add_all(
        [
            entry,
            Enrolment(course_id=graded.exam.course_id, user_id=student.id, role="student"),
            Enrolment(course_id=elsewhere.course_id, user_id=student.id, role="student"),
        ]
    )
    await db_session.flush()

    response = await client.post(
        f"/api/courses/{graded.exam.course_id}/students/{entry.id}/promote",
        headers=graded.headers,
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "student_in_another_course"
    assert student.role_enum == UserRole.STUDENT
