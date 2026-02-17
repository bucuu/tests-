from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import PostStatus
from app.models.linkedin_account import LinkedInAccount
from app.models.post import Post

router = APIRouter(tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")


def _get_account(request: Request, db: Session) -> LinkedInAccount | None:
    account_id = request.session.get("account_id")
    if not account_id:
        return None
    return db.get(LinkedInAccount, account_id)


@router.get("/")
async def dashboard(request: Request, db: Session = Depends(get_db)):
    """Main dashboard - shows all posts."""
    account = _get_account(request, db)
    if not account:
        return RedirectResponse(url="/login", status_code=303)

    posts = (
        db.query(Post)
        .filter(Post.account_id == account.id)
        .order_by(Post.created_at.desc())
        .all()
    )
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "posts": posts,
            "account": account,
            "active_page": "dashboard",
        },
    )


@router.get("/login")
async def login_page(request: Request):
    """Login / connect LinkedIn page."""
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "active_page": "login"},
    )


@router.get("/posts/new")
async def new_post_page(request: Request, db: Session = Depends(get_db)):
    """Create new post page."""
    account = _get_account(request, db)
    if not account:
        return RedirectResponse(url="/login", status_code=303)

    return templates.TemplateResponse(
        "post_editor.html",
        {
            "request": request,
            "account": account,
            "post": None,
            "active_page": "new_post",
        },
    )


@router.get("/posts/{post_id}")
async def post_detail_page(
    request: Request, post_id: int, db: Session = Depends(get_db)
):
    """View single post details with action buttons."""
    account = _get_account(request, db)
    if not account:
        return RedirectResponse(url="/login", status_code=303)

    post = db.get(Post, post_id)
    if not post or post.account_id != account.id:
        return RedirectResponse(url="/", status_code=303)

    return templates.TemplateResponse(
        "post_detail.html",
        {
            "request": request,
            "post": post,
            "account": account,
            "active_page": "detail",
        },
    )


@router.get("/posts/{post_id}/edit")
async def edit_post_page(
    request: Request, post_id: int, db: Session = Depends(get_db)
):
    """Edit an existing draft post."""
    account = _get_account(request, db)
    if not account:
        return RedirectResponse(url="/login", status_code=303)

    post = db.get(Post, post_id)
    if not post or post.account_id != account.id:
        return RedirectResponse(url="/", status_code=303)

    if post.status != PostStatus.DRAFT:
        return RedirectResponse(url=f"/posts/{post_id}", status_code=303)

    return templates.TemplateResponse(
        "post_editor.html",
        {
            "request": request,
            "post": post,
            "account": account,
            "active_page": "edit",
        },
    )


@router.get("/history")
async def history_page(request: Request, db: Session = Depends(get_db)):
    """View post history (posted and failed)."""
    account = _get_account(request, db)
    if not account:
        return RedirectResponse(url="/login", status_code=303)

    posts = (
        db.query(Post)
        .filter(
            Post.account_id == account.id,
            Post.status.in_([PostStatus.POSTED, PostStatus.FAILED]),
        )
        .order_by(Post.posted_at.desc())
        .all()
    )
    return templates.TemplateResponse(
        "history.html",
        {
            "request": request,
            "posts": posts,
            "account": account,
            "active_page": "history",
        },
    )
