"""Enums of the attendance app."""

from enum import StrEnum


class FileKind(StrEnum):
    PUNCHES = "punches"  # IN_OUT file: one row per employee and day, straight from the fingerprint machines
    SUMMARY = "summary"  # BẢNG CHẤM CÔNG: one row per employee, one column per day, checked by HR


class EntryKind(StrEnum):
    """What the hours of a code in the summary file stand for."""

    WORK = "work"
    SATURDAY = "saturday"
    OVERTIME = "overtime"
    LEAVE = "leave"  # paid by the company
    INSURANCE = "insurance"  # paid by social insurance
    UNPAID = "unpaid"
    HOLIDAY = "holiday"
    OTHER = "other"  # a code this app does not know yet: shown as it is


class DayStatus(StrEnum):
    FULL = "full"
    SLIGHT = "slight"  # short of a few minutes
    SHORT = "short"
    MISSING_PUNCH = "missing_punch"
    ABSENT = "absent"  # a working day without punches, leave or anything else
    LEAVE = "leave"
    ADDED = "added"  # HR credited the day although the machines have no full pair of punches
    HOLIDAY = "holiday"
    EXTRA = "extra"  # worked on a day off
    OFF = "off"
    INACTIVE = "inactive"  # before the first / after the last activity of the employee
    NO_DATA = "no_data"  # no file covers the day yet
