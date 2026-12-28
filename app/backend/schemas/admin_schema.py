from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from models.user import AccountStatus, UserRole
from schemas.auth_schema import (
    NormalizedEmail,
    NormalizedPersonName,
    NormalizedStudentNumber,
    StrongPassword,
)


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str
    role: UserRole
    status: AccountStatus
    student_number: str | None = None
    created_at: datetime
    active_session: bool = False


class AdminUserListResponse(BaseModel):
    items: list[AdminUserResponse]
    total: int
    limit: int
    offset: int


class AdminSummaryResponse(BaseModel):
    total_users: int
    active_users: int
    disabled_users: int
    admins: int
    professors: int
    students: int
    signed_in_users: int


class DailySignIns(BaseModel):
    day: date
    count: int


class SignedInUser(BaseModel):
    user_id: UUID
    name: str
    email: str
    last_active_at: datetime


class AdminActivityResponse(BaseModel):
    sign_ins: list[DailySignIns]
    signed_in: list[SignedInUser]


class CreateAdminUserRequest(BaseModel):
    first_name: NormalizedPersonName
    last_name: NormalizedPersonName
    email: NormalizedEmail
    password: StrongPassword
    role: UserRole = UserRole.STUDENT
    status: AccountStatus = AccountStatus.ACTIVE
    student_number: NormalizedStudentNumber | None = None

    @model_validator(mode="after")
    def validate_student_number_matches_role(self) -> "CreateAdminUserRequest":
        if self.role == UserRole.STUDENT and not self.student_number:
            raise ValueError("Student number is required for student accounts")

        if self.role != UserRole.STUDENT and self.student_number is not None:
            raise ValueError("Student number is only applicable to student accounts")

        return self


class UpdateAdminUserRequest(BaseModel):
    first_name: NormalizedPersonName | None = None
    last_name: NormalizedPersonName | None = None
    email: NormalizedEmail | None = None
    student_number: NormalizedStudentNumber | None = None


class UpdateUserRoleRequest(BaseModel):
    role: UserRole


class UpdateUserStatusRequest(BaseModel):
    status: AccountStatus


class CleanupArchivesRequest(BaseModel):
    confirmed: bool = False


class CleanupArchivesResponse(BaseModel):
    scanned_images: int
    exam_records: int
