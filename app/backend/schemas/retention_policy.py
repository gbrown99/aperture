from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS = 12
DEFAULT_EXAM_RECORD_RETENTION_MONTHS = 12
MAX_RETENTION_MONTHS = 72


class RetentionPolicyUpsertRequest(BaseModel):
    scanned_image_retention_months: int = Field(
        default=DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS,
        ge=DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS,
        le=MAX_RETENTION_MONTHS,
    )
    exam_record_retention_months: int = Field(
        default=DEFAULT_EXAM_RECORD_RETENTION_MONTHS,
        ge=DEFAULT_EXAM_RECORD_RETENTION_MONTHS,
        le=MAX_RETENTION_MONTHS,
    )
    retain_anonymized_analytics: bool = True


class RetentionPolicyResponse(BaseModel):
    id: UUID
    owner_user_id: UUID
    scanned_image_retention_months: int
    exam_record_retention_months: int
    retain_anonymized_analytics: bool
    source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class RecommendedRetentionPolicy(BaseModel):
    scanned_image_retention_months: int = DEFAULT_SCANNED_IMAGE_RETENTION_MONTHS
    exam_record_retention_months: int = DEFAULT_EXAM_RECORD_RETENTION_MONTHS
    retain_anonymized_analytics: bool = True
    maximum_retention_months: int = MAX_RETENTION_MONTHS
    basis: str = "Default retention schedule"
    # Links to the written policy. Empty until an institution adds its own.
    source_urls: list[str] = Field(default_factory=list)


class RetentionPolicyStatusResponse(BaseModel):
    configured: bool
    policy: RetentionPolicyResponse | None
    recommended: RecommendedRetentionPolicy = Field(default_factory=RecommendedRetentionPolicy)
