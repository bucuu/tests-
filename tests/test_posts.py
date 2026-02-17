"""Tests for the post service - state machine and approval guard.

These are the CRITICAL guardrail tests that verify nothing gets
posted without explicit approval (human-in-the-loop guarantee).
"""

from datetime import datetime, timedelta, timezone

import pytest

from app.models.enums import PostSource, PostStatus
from app.services.post_service import InvalidStateTransition, PostService


@pytest.fixture
def post_service():
    return PostService()


class TestCreateDraft:
    def test_create_manual_draft(self, post_service, db_session, sample_account):
        post = post_service.create_draft(
            db_session,
            account_id=sample_account.id,
            content="Test post content",
            source=PostSource.MANUAL,
        )
        assert post.status == PostStatus.DRAFT
        assert post.source == PostSource.MANUAL
        assert post.content == "Test post content"
        assert post.approved_at is None
        assert post.posted_at is None

    def test_create_ai_draft(self, post_service, db_session, sample_account):
        post = post_service.create_draft(
            db_session,
            account_id=sample_account.id,
            content="AI generated content",
            source=PostSource.AI_GENERATED,
            ai_prompt="Write about AI",
        )
        assert post.status == PostStatus.DRAFT
        assert post.source == PostSource.AI_GENERATED
        assert post.ai_prompt == "Write about AI"


class TestApproval:
    def test_approve_draft(self, post_service, db_session, sample_draft):
        post = post_service.approve(db_session, sample_draft.id)
        assert post.status == PostStatus.APPROVED
        assert post.approved_at is not None

    def test_cannot_approve_rejected_post(self, post_service, db_session, sample_draft):
        post_service.reject(db_session, sample_draft.id)
        with pytest.raises(InvalidStateTransition):
            post_service.approve(db_session, sample_draft.id)

    def test_cannot_approve_already_approved(self, post_service, db_session, sample_draft):
        post_service.approve(db_session, sample_draft.id)
        with pytest.raises(InvalidStateTransition):
            post_service.approve(db_session, sample_draft.id)


class TestRejection:
    def test_reject_draft(self, post_service, db_session, sample_draft):
        post = post_service.reject(db_session, sample_draft.id, reason="Not good enough")
        assert post.status == PostStatus.REJECTED
        assert post.rejected_at is not None
        assert post.rejection_reason == "Not good enough"

    def test_reject_without_reason(self, post_service, db_session, sample_draft):
        post = post_service.reject(db_session, sample_draft.id)
        assert post.status == PostStatus.REJECTED
        assert post.rejection_reason is None

    def test_cannot_reject_approved_post(self, post_service, db_session, sample_draft):
        post_service.approve(db_session, sample_draft.id)
        with pytest.raises(InvalidStateTransition):
            post_service.reject(db_session, sample_draft.id)


class TestSchedule:
    def test_schedule_approved_post(self, post_service, db_session, sample_draft):
        post_service.approve(db_session, sample_draft.id)
        scheduled_time = datetime.now(timezone.utc) + timedelta(hours=2)
        post = post_service.schedule(db_session, sample_draft.id, scheduled_time)
        assert post.status == PostStatus.SCHEDULED
        assert post.scheduled_at is not None

    def test_cannot_schedule_draft_directly(self, post_service, db_session, sample_draft):
        """CRITICAL: Cannot schedule without approval."""
        scheduled_time = datetime.now(timezone.utc) + timedelta(hours=2)
        with pytest.raises(InvalidStateTransition):
            post_service.schedule(db_session, sample_draft.id, scheduled_time)

    def test_cannot_schedule_rejected_post(self, post_service, db_session, sample_draft):
        post_service.reject(db_session, sample_draft.id)
        scheduled_time = datetime.now(timezone.utc) + timedelta(hours=2)
        with pytest.raises(InvalidStateTransition):
            post_service.schedule(db_session, sample_draft.id, scheduled_time)


class TestApproveAndSchedule:
    def test_approve_and_schedule(self, post_service, db_session, sample_draft):
        scheduled_time = datetime.now(timezone.utc) + timedelta(hours=2)
        post = post_service.approve_and_schedule(
            db_session, sample_draft.id, scheduled_time
        )
        assert post.status == PostStatus.SCHEDULED
        assert post.approved_at is not None
        assert post.scheduled_at is not None


class TestPublish:
    @pytest.mark.asyncio
    async def test_cannot_publish_draft_directly(
        self, post_service, db_session, sample_draft
    ):
        """CRITICAL: Cannot publish without approval. This is the core guardrail."""
        from unittest.mock import AsyncMock

        mock_client = AsyncMock()
        with pytest.raises(InvalidStateTransition):
            await post_service.publish(db_session, sample_draft.id, mock_client)

    @pytest.mark.asyncio
    async def test_cannot_publish_rejected_post(
        self, post_service, db_session, sample_draft
    ):
        post_service.reject(db_session, sample_draft.id)
        from unittest.mock import AsyncMock

        mock_client = AsyncMock()
        with pytest.raises(InvalidStateTransition):
            await post_service.publish(db_session, sample_draft.id, mock_client)

    @pytest.mark.asyncio
    async def test_publish_approved_post(
        self, post_service, db_session, sample_draft
    ):
        """Approved posts CAN be published."""
        from unittest.mock import AsyncMock

        post_service.approve(db_session, sample_draft.id)
        mock_client = AsyncMock()
        mock_client.create_text_post.return_value = "urn:li:share:12345"

        post = await post_service.publish(db_session, sample_draft.id, mock_client)
        assert post.status == PostStatus.POSTED
        assert post.posted_at is not None
        assert post.linkedin_post_urn == "urn:li:share:12345"

    @pytest.mark.asyncio
    async def test_publish_failure_sets_failed_status(
        self, post_service, db_session, sample_draft
    ):
        from unittest.mock import AsyncMock

        post_service.approve(db_session, sample_draft.id)
        mock_client = AsyncMock()
        mock_client.create_text_post.side_effect = Exception("API Error")

        post = await post_service.publish(db_session, sample_draft.id, mock_client)
        assert post.status == PostStatus.FAILED


class TestUpdateDraft:
    def test_update_draft_content(self, post_service, db_session, sample_draft):
        post = post_service.update_draft(
            db_session, sample_draft.id, "Updated content"
        )
        assert post.content == "Updated content"

    def test_cannot_update_approved_post(self, post_service, db_session, sample_draft):
        post_service.approve(db_session, sample_draft.id)
        with pytest.raises(InvalidStateTransition):
            post_service.update_draft(db_session, sample_draft.id, "New content")

    def test_cannot_update_nonexistent_post(self, post_service, db_session):
        with pytest.raises(ValueError):
            post_service.update_draft(db_session, 99999, "Content")


class TestListPosts:
    def test_list_all_posts(self, post_service, db_session, sample_draft):
        posts = post_service.list_posts(db_session)
        assert len(posts) >= 1

    def test_list_by_status(self, post_service, db_session, sample_draft):
        drafts = post_service.list_posts(db_session, status=PostStatus.DRAFT)
        assert all(p.status == PostStatus.DRAFT for p in drafts)

    def test_list_by_account(self, post_service, db_session, sample_draft):
        posts = post_service.list_posts(
            db_session, account_id=sample_draft.account_id
        )
        assert all(p.account_id == sample_draft.account_id for p in posts)
