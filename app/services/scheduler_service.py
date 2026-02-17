import asyncio
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import SessionLocal
from app.models.enums import PostStatus
from app.models.post import Post
from app.services.linkedin_api import LinkedInAPIClient
from app.services.token_service import token_service

logger = logging.getLogger(__name__)

# LinkedIn peak engagement times (hour, minute)
# Tue-Thu are highest engagement days
PEAK_HOURS_WEEKDAY = [8, 9, 10, 12, 17, 18]  # Tue-Thu peak
OFFPEAK_HOURS_WEEKDAY = [9, 12]  # Mon, Fri fallback
PEAK_DAYS = {1, 2, 3}  # Tuesday, Wednesday, Thursday (0=Monday)
OFFPEAK_DAYS = {0, 4}  # Monday, Friday


class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()

    def start(self):
        """Start the scheduler with a job to check for due posts every minute."""
        self.scheduler.add_job(
            self._check_and_publish_due_posts,
            trigger="interval",
            minutes=1,
            id="post_publisher",
            replace_existing=True,
        )
        self.scheduler.start()
        logger.info("Scheduler started - checking for due posts every minute")

    def shutdown(self):
        """Gracefully stop the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")

    async def _check_and_publish_due_posts(self):
        """Find all SCHEDULED posts whose scheduled_at <= now, and publish them."""
        db = SessionLocal()
        try:
            now = datetime.now(timezone.utc)
            due_posts = (
                db.query(Post)
                .filter(
                    Post.status == PostStatus.SCHEDULED,
                    Post.scheduled_at <= now,
                )
                .all()
            )

            for post in due_posts:
                try:
                    token = await token_service.get_valid_token(post.account, db)
                    client = LinkedInAPIClient(token)

                    from app.services.post_service import post_service

                    await post_service.publish(db, post.id, client)
                    logger.info(f"Successfully published post {post.id}")
                except Exception as e:
                    logger.error(f"Failed to publish post {post.id}: {e}")
                    post.status = PostStatus.FAILED
                    db.commit()
        finally:
            db.close()

    def get_next_peak_time(self, timezone_str: str = "Europe/Istanbul") -> datetime:
        """Calculate the next LinkedIn peak posting time for the given timezone.

        Peak times (Tue-Thu): 8:00, 9:00, 10:00, 12:00, 17:00, 18:00
        Off-peak (Mon, Fri): 9:00, 12:00
        Weekend: rolls to next Tuesday 8:00
        """
        tz = ZoneInfo(timezone_str)
        now = datetime.now(tz)
        current_day = now.weekday()  # 0=Mon, 6=Sun

        # Try today first, then look ahead up to 7 days
        for day_offset in range(8):
            check_date = now + timedelta(days=day_offset)
            check_day = check_date.weekday()

            if check_day in PEAK_DAYS:
                hours = PEAK_HOURS_WEEKDAY
            elif check_day in OFFPEAK_DAYS:
                hours = OFFPEAK_HOURS_WEEKDAY
            else:
                # Weekend - skip
                continue

            for hour in hours:
                candidate = check_date.replace(
                    hour=hour, minute=0, second=0, microsecond=0
                )
                if candidate > now:
                    # Return in UTC for storage
                    return candidate.astimezone(timezone.utc)

        # Fallback: next Tuesday at 8 AM
        days_until_tuesday = (1 - current_day) % 7 or 7
        next_tuesday = now + timedelta(days=days_until_tuesday)
        fallback = next_tuesday.replace(hour=8, minute=0, second=0, microsecond=0)
        return fallback.astimezone(timezone.utc)

    def get_peak_times_for_week(
        self, timezone_str: str = "Europe/Istanbul",
    ) -> list[datetime]:
        """Get all remaining peak times for the current week."""
        tz = ZoneInfo(timezone_str)
        now = datetime.now(tz)
        times = []

        for day_offset in range(7):
            check_date = now + timedelta(days=day_offset)
            check_day = check_date.weekday()

            if check_day in PEAK_DAYS:
                hours = PEAK_HOURS_WEEKDAY
            elif check_day in OFFPEAK_DAYS:
                hours = OFFPEAK_HOURS_WEEKDAY
            else:
                continue

            for hour in hours:
                candidate = check_date.replace(
                    hour=hour, minute=0, second=0, microsecond=0
                )
                if candidate > now:
                    times.append(candidate.astimezone(timezone.utc))

        return times


scheduler_service = SchedulerService()
