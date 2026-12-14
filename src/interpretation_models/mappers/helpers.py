import datetime

from interpretation_models.models import SourceContext
from zoneinfo import ZoneInfo


def localize_date(
    date: datetime.datetime, timezone: str | None = None
) -> datetime.datetime:
    """Attach the given timezone to a naive datetime (or convert an aware one)."""
    if timezone is None:
        return date
    local_tz = ZoneInfo(timezone)
    return (
        date.replace(tzinfo=local_tz)
        if date.tzinfo is None
        else date.astimezone(local_tz)
    )


def convert_date_to_utc(
    date: datetime.datetime, timezone: str | None = None
) -> datetime.datetime:
    if timezone is None:
        return date
    return localize_date(date, timezone).astimezone(datetime.timezone.utc)


def id_generate(context: SourceContext, native_id: str) -> str:
    return f"{context.database}:{context.project}:{native_id}"
