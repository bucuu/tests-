from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import PostSource, PostStatus
from app.schemas.post import (
    AIGenerateRequest,
    PostCreateRequest,
    PostResponse,
    PostUpdateRequest,
    RejectRequest,
    ScheduleRequest,
    SuggestedTimeResponse,
)
from app.services.linkedin_api import LinkedInAPIClient
from app.services.post_service import InvalidStateTransition, post_service
from app.services.token_service import token_service

router = APIRouter(prefix="/api/posts", tags=["posts"])


def _get_account_id(request: Request) -> int:
    account_id = request.session.get("account_id")
    if not account_id:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return account_id


@router.get("/", response_model=list[PostResponse])
async def list_posts(
    status: PostStatus | None = None,
    request: Request = None,
    db: Session = Depends(get_db),
):
    """List all posts, optionally filtered by status."""
    account_id = _get_account_id(request)
    posts = post_service.list_posts(db, status=status, account_id=account_id)
    return posts


@router.post("/", response_model=PostResponse)
async def create_manual_post(
    payload: PostCreateRequest,
    request: Request = None,
    db: Session = Depends(get_db),
):
    """Create a manual draft post."""
    _get_account_id(request)
    return post_service.create_draft(
        db,
        account_id=payload.account_id,
        content=payload.content,
        source=PostSource.MANUAL,
        visibility=payload.visibility,
    )


@router.post("/generate", response_model=PostResponse)
async def generate_ai_post(
    payload: AIGenerateRequest,
    request: Request = None,
    db: Session = Depends(get_db),
):
    """Use the AI agent to generate a draft post."""
    _get_account_id(request)
    from app.agent.agent import create_content_agent

    agent = create_content_agent()
    prompt_text = (
        f"Create a LinkedIn post about: {payload.prompt}\n"
        f"Tone: {payload.tone}\n"
        f"Length: {payload.length}"
    )
    result = agent.invoke({"input": prompt_text})
    content = result.get("output", "")

    return post_service.create_draft(
        db,
        account_id=payload.account_id,
        content=content,
        source=PostSource.AI_GENERATED,
        ai_prompt=payload.prompt,
    )


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, db: Session = Depends(get_db)):
    """Get a single post by ID."""
    post = post_service.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: int, payload: PostUpdateRequest, db: Session = Depends(get_db)
):
    """Update draft content (only allowed in DRAFT status)."""
    try:
        return post_service.update_draft(db, post_id, payload.content)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransition as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{post_id}/approve", response_model=PostResponse)
async def approve_post(post_id: int, db: Session = Depends(get_db)):
    """Approve a draft post. This is the HUMAN-IN-THE-LOOP gate."""
    try:
        return post_service.approve(db, post_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransition as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{post_id}/reject", response_model=PostResponse)
async def reject_post(
    post_id: int, payload: RejectRequest, db: Session = Depends(get_db)
):
    """Reject a draft post with optional reason."""
    try:
        return post_service.reject(db, post_id, payload.reason)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransition as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{post_id}/schedule", response_model=PostResponse)
async def schedule_post(
    post_id: int, payload: ScheduleRequest, db: Session = Depends(get_db)
):
    """Schedule an approved post for a specific time."""
    try:
        return post_service.schedule(db, post_id, payload.scheduled_at)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransition as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{post_id}/approve-and-schedule", response_model=PostResponse)
async def approve_and_schedule(
    post_id: int, payload: ScheduleRequest, db: Session = Depends(get_db)
):
    """Approve and schedule in one call (still requires explicit user action)."""
    try:
        return post_service.approve_and_schedule(db, post_id, payload.scheduled_at)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except InvalidStateTransition as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{post_id}/post-now", response_model=PostResponse)
async def post_now(
    post_id: int, request: Request = None, db: Session = Depends(get_db)
):
    """Immediately publish an approved post."""
    post = post_service.get_post(db, post_id)
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.status != PostStatus.APPROVED:
        raise HTTPException(
            status_code=400,
            detail="Post must be approved first. Nothing gets posted without approval.",
        )
    try:
        token = await token_service.get_valid_token(post.account, db)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

    client = LinkedInAPIClient(token)
    return await post_service.publish(db, post_id, client)


@router.get("/suggest-time/{account_id}", response_model=SuggestedTimeResponse)
async def suggest_peak_time(account_id: int, db: Session = Depends(get_db)):
    """Suggest the next peak posting time based on account timezone."""
    from app.models.linkedin_account import LinkedInAccount
    from app.services.scheduler_service import scheduler_service

    account = db.get(LinkedInAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    suggested = scheduler_service.get_next_peak_time(account.timezone)
    return SuggestedTimeResponse(suggested_time=suggested, timezone=account.timezone)
