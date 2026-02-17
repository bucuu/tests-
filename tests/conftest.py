from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models.enums import PostSource, PostStatus
from app.models.linkedin_account import LinkedInAccount
from app.models.post import Post

TEST_DB_URL = "sqlite:///./test_linkedin_agent.db"


@pytest.fixture
def db_session():
    """Create a fresh database session for each test."""
    engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def sample_account(db_session):
    """Create a sample LinkedIn account for testing."""
    account = LinkedInAccount(
        linkedin_person_urn="urn:li:person:test123",
        display_name="Test User",
        email="test@example.com",
        access_token_encrypted="encrypted_token_placeholder",
        token_expires_at=datetime.now(timezone.utc) + timedelta(days=60),
        timezone="Europe/Istanbul",
    )
    db_session.add(account)
    db_session.commit()
    db_session.refresh(account)
    return account


@pytest.fixture
def sample_draft(db_session, sample_account):
    """Create a sample draft post for testing."""
    post = Post(
        account_id=sample_account.id,
        content="This is a test LinkedIn post about AI and technology.",
        status=PostStatus.DRAFT,
        source=PostSource.MANUAL,
        visibility="PUBLIC",
    )
    db_session.add(post)
    db_session.commit()
    db_session.refresh(post)
    return post
