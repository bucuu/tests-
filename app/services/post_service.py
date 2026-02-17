from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import PostSource, PostStatus
from app.models.post import Post
from app.services.linkedin_api import LinkedInAPIClient


class InvalidStateTransition(Exception):
    pass


class PostService:
    def create_draft(
        self,
        db: Session,
        account_id: int,
        content: str,
        source: PostSource,
        ai_prompt: str | None = None,
        visibility: str = "PUBLIC",
    ) -> Post:
        """Create a post in DRAFT status. This is the ONLY creation path."""
        post = Post(
            account_id=account_id,
            content=content,
            status=PostStatus.DRAFT,
            source=source,
            ai_prompt=ai_prompt,
            visibility=visibility,
        )
        db.add(post)
        db.commit()
        db.refresh(post)
        return post

    def update_draft(self, db: Session, post_id: int, content: str) -> Post:
        """Update content of a draft post. Only allowed in DRAFT status."""
        post = db.get(Post, post_id)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        if post.status != PostStatus.DRAFT:
            raise InvalidStateTransition(
                f"Cannot edit post in '{post.status.value}' status. Only drafts can be edited."
            )
        post.content = content
        post.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(post)
        return post

    def approve(self, db: Session, post_id: int) -> Post:
        """Transition: draft -> approved. Sets approved_at timestamp."""
        post = db.get(Post, post_id)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        if post.status != PostStatus.DRAFT:
            raise InvalidStateTransition(
                f"Cannot approve post in '{post.status.value}' status. Only drafts can be approved."
            )
        post.status = PostStatus.APPROVED
        post.approved_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(post)
        return post

    def reject(self, db: Session, post_id: int, reason: str | None = None) -> Post:
        """Transition: draft -> rejected."""
        post = db.get(Post, post_id)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        if post.status != PostStatus.DRAFT:
            raise InvalidStateTransition(
                f"Cannot reject post in '{post.status.value}' status. Only drafts can be rejected."
            )
        post.status = PostStatus.REJECTED
        post.rejected_at = datetime.now(timezone.utc)
        post.rejection_reason = reason
        db.commit()
        db.refresh(post)
        return post

    def schedule(self, db: Session, post_id: int, scheduled_at: datetime) -> Post:
        """Transition: approved -> scheduled. REQUIRES prior approval."""
        post = db.get(Post, post_id)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        if post.status != PostStatus.APPROVED:
            raise InvalidStateTransition(
                f"Cannot schedule post in '{post.status.value}' status. Post must be approved first."
            )
        post.status = PostStatus.SCHEDULED
        post.scheduled_at = scheduled_at
        db.commit()
        db.refresh(post)
        return post

    def approve_and_schedule(
        self, db: Session, post_id: int, scheduled_at: datetime
    ) -> Post:
        """Convenience: approve + schedule in one step (still explicit user action)."""
        self.approve(db, post_id)
        return self.schedule(db, post_id, scheduled_at)

    async def publish(
        self, db: Session, post_id: int, linkedin_client: LinkedInAPIClient
    ) -> Post:
        """Transition: approved/scheduled -> posted. Called by scheduler or 'Post Now'."""
        post = db.get(Post, post_id)
        if not post:
            raise ValueError(f"Post {post_id} not found")
        if post.status not in (PostStatus.APPROVED, PostStatus.SCHEDULED):
            raise InvalidStateTransition(
                f"Cannot publish post in '{post.status.value}' status. "
                "Post must be approved or scheduled."
            )
        try:
            urn = await linkedin_client.create_text_post(
                author_urn=post.account.linkedin_person_urn,
                text=post.content,
                visibility=post.visibility,
            )
            post.status = PostStatus.POSTED
            post.posted_at = datetime.now(timezone.utc)
            post.linkedin_post_urn = urn
        except Exception:
            post.status = PostStatus.FAILED
        db.commit()
        db.refresh(post)
        return post

    def get_post(self, db: Session, post_id: int) -> Post | None:
        return db.get(Post, post_id)

    def list_posts(
        self, db: Session, status: PostStatus | None = None, account_id: int | None = None
    ) -> list[Post]:
        query = db.query(Post)
        if status:
            query = query.filter(Post.status == status)
        if account_id:
            query = query.filter(Post.account_id == account_id)
        return query.order_by(Post.created_at.desc()).all()


post_service = PostService()
