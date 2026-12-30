"""Daily editions run from 02:00 UTC to 02:00 UTC, including during DST."""

from datetime import UTC, date, datetime, timedelta

ROLLOVER = timedelta(hours=2)
REWIND_START = date(2026, 12, 30)


def edition_day(now: datetime | None = None) -> date:
    instant = datetime.now(UTC) if now is None else now.astimezone(UTC)
    return (instant - ROLLOVER).date()


def seconds_to_rollover(day: date, now: datetime | None = None) -> float:
    # Anchor to the edition we just served, even if refresh crossed the cutoff.
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), UTC) + ROLLOVER
    return max(0.0, (end - (now or datetime.now(UTC))).total_seconds())
