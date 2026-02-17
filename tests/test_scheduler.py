"""Tests for the scheduler service - peak time calculation logic."""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import pytest

from app.services.scheduler_service import SchedulerService


@pytest.fixture
def scheduler():
    return SchedulerService()


class TestGetNextPeakTime:
    def test_returns_future_time(self, scheduler):
        """Peak time suggestion should always be in the future."""
        result = scheduler.get_next_peak_time("Europe/Istanbul")
        now = datetime.now(timezone.utc)
        assert result > now

    def test_returns_utc_time(self, scheduler):
        """Peak time should be returned in UTC."""
        result = scheduler.get_next_peak_time("Europe/Istanbul")
        assert result.tzinfo is not None

    def test_peak_time_on_weekday(self, scheduler):
        """Peak times should be on weekdays (Mon-Fri), never weekends."""
        result = scheduler.get_next_peak_time("Europe/Istanbul")
        # Convert to local time to check day of week
        tz = ZoneInfo("Europe/Istanbul")
        local_time = result.astimezone(tz)
        assert local_time.weekday() < 5  # 0=Mon, 4=Fri

    def test_different_timezones(self, scheduler):
        """Should work with different timezones."""
        ist = scheduler.get_next_peak_time("Europe/Istanbul")
        utc = scheduler.get_next_peak_time("UTC")
        # Both should be valid future times
        now = datetime.now(timezone.utc)
        assert ist > now
        assert utc > now

    def test_peak_hours_are_valid(self, scheduler):
        """Peak time hours should be within known peak hours."""
        result = scheduler.get_next_peak_time("Europe/Istanbul")
        tz = ZoneInfo("Europe/Istanbul")
        local_time = result.astimezone(tz)
        valid_hours = {8, 9, 10, 12, 17, 18}
        assert local_time.hour in valid_hours


class TestGetPeakTimesForWeek:
    def test_returns_multiple_times(self, scheduler):
        """Should return multiple peak time slots."""
        times = scheduler.get_peak_times_for_week("Europe/Istanbul")
        assert len(times) > 0

    def test_all_times_are_future(self, scheduler):
        """All returned times should be in the future."""
        now = datetime.now(timezone.utc)
        times = scheduler.get_peak_times_for_week("Europe/Istanbul")
        for t in times:
            assert t > now

    def test_times_are_sorted(self, scheduler):
        """Times should be in chronological order."""
        times = scheduler.get_peak_times_for_week("Europe/Istanbul")
        for i in range(len(times) - 1):
            assert times[i] < times[i + 1]
