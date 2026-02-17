from datetime import datetime

from pydantic import BaseModel


class LinkedInAccountResponse(BaseModel):
    id: int
    linkedin_person_urn: str
    display_name: str | None = None
    email: str | None = None
    timezone: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class TimezoneUpdateRequest(BaseModel):
    timezone: str
