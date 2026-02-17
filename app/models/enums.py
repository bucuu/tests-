import enum


class PostStatus(str, enum.Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    POSTED = "posted"
    REJECTED = "rejected"
    FAILED = "failed"


class PostSource(str, enum.Enum):
    AI_GENERATED = "ai_generated"
    MANUAL = "manual"
