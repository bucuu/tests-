from sqlalchemy import Column, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database import Base
from app.models.enums import PostSource, PostStatus


class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account_id = Column(Integer, ForeignKey("linkedin_accounts.id"), nullable=False)
    content = Column(Text, nullable=False)
    visibility = Column(String(32), default="PUBLIC")
    status = Column(Enum(PostStatus), nullable=False, default=PostStatus.DRAFT)
    source = Column(Enum(PostSource), nullable=False)
    ai_prompt = Column(Text, nullable=True)
    scheduled_at = Column(DateTime, nullable=True)
    posted_at = Column(DateTime, nullable=True)
    linkedin_post_urn = Column(String(256), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    account = relationship("LinkedInAccount", back_populates="posts")

    def __repr__(self) -> str:
        return f"<Post(id={self.id}, status={self.status}, source={self.source})>"
