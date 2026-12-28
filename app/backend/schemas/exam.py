import uuid
from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from schemas.canvas_schema import CanvasId


def _keep_wall_time(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


# The website sends the time on the wall, with no time zone. Without this, the database
# driver would assume it's in the server's own time zone and shift it.
ExamTime = Annotated[datetime, AfterValidator(_keep_wall_time)]


class CreateExamRequest(BaseModel):
    name: str
    description: str | None = None
    start_time: ExamTime | None = None
    end_time: ExamTime | None = None
    role: str
    course_id: uuid.UUID
    exam_template_id: uuid.UUID
    canvas_assignment_id: CanvasId | None = None


class UpdateExamRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    start_time: ExamTime | None = None
    end_time: ExamTime | None = None
    role: str | None = None
    course_id: uuid.UUID | None = None
    exam_template_id: uuid.UUID | None = None
    delete_answer_keys: bool = False


class ExamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    start_time: datetime | None
    end_time: datetime | None
    role: str
    course_id: uuid.UUID
    exam_template_id: uuid.UUID | None
    created_by: uuid.UUID | None
    created_at: datetime
    released: bool = False
    is_graded: bool = False
    # Whether any submission has been graded yet, regardless of whether every
    # scan has been. Unlike is_graded above (list_exams_by_course's "every
    # currently-uploaded scan is graded" completion badge), this is what the
    # answer-key page uses to know it should lock editing.
    has_any_grade: bool = False
    has_scans: bool = False
    total_scans: int = 0
    graded_scans: int = 0
    failed_scans: int = 0
    has_answer_key: bool = False
    answer_keys_complete: bool = False
    template_registered: bool = False
    pending_review_request_count: int = 0
    ambiguous_grade_count: int = 0
    template_missing: bool = False
    template_warning: str | None = None
    generated_pdf_path: str | None = None
    canvas_assignment_id: CanvasId | None = None
    canvas_assignment_name: str | None = None


class ExamReleaseAuditEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    exam_id: uuid.UUID
    actor_user_id: uuid.UUID | None
    actor_name: str | None
    event_type: str
    created_at: datetime
