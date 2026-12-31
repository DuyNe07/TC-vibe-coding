"""Moments are shown in company time, whatever the clock of the server is set to."""

from datetime import UTC, datetime

from frontend.core.formatting import format_datetime


def test_a_utc_moment_is_shown_in_vietnam_time() -> None:
    assert format_datetime(datetime(2026, 12, 30, 23, 30, tzinfo=UTC)) == "31/12/2026 06:30"
    assert format_datetime(datetime(2026, 12, 30, 23, 30)) == "30/12/2026 23:30", "no zone: taken as it is"
    assert format_datetime(None) == "-"
