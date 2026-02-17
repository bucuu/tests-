from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import PostSource, PostStatus


class PostCreateRequest(BaseModel):
    account_id: int
    content: str = Field(min_length=1, max_length=3000)
    visibility: str = "PUBLIC"


class AIGenerateRequest(BaseModel):
    account_id: int
    prompt: str = Field(min_length=1, max_length=1000)
    tone: str = "professional"
    length: str = "medium"


class PostUpdateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=3000)


class RejectRequest(BaseModel):
    reason: str | None = None


class ScheduleRequest(BaseModel):
    scheduled_at: datetime


class PostResponse(BaseModel):
    id: int
    account_id: int
    content: str
    visibility: str
    status: PostStatus
    source: PostSource
    ai_prompt: str | None = None
    scheduled_at: datetime | None = None
    posted_at: datetime | None = None
    linkedin_post_urn: str | None = None
    approved_at: datetime | None = None
    rejected_at: datetime | None = None
    rejection_reason: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class SuggestedTimeResponse(BaseModel):
    suggested_time: datetime
    timezone: str
