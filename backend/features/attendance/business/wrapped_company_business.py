"""BR-12, BR-13: one employee among the others - company, team, the person met most often at the machine."""

from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Callable
from datetime import date, timedelta
from statistics import mean, pstdev
from typing import Any

from backend.core.base import BaseBusiness
from backend.features.attendance.business.wrapped_person_business import WrappedPersonBusiness, clock
from backend.features.attendance.constants import (
    WRAPPED_BUDDY_MINUTES,
    WRAPPED_GONE_DAYS,
    WRAPPED_MIN_DAYS,
    WRAPPED_MIN_TEAM,
)
from backend.features.attendance.models.wrapped import PersonYear

Metric = Callable[[PersonYear], float]
Unit = tuple[str, ...]
METRICS: dict[str, Metric] = {"early": lambda p: p.before, "full": lambda p: p.full_share, "late": lambda p: p.after}
HOLIDAYS = (
    ((1, 1), (1, 4), "Tết Dương lịch"), ((1, 5), (3, 10), "Tết Nguyên đán"), ((4, 1), (4, 28), "Giỗ Tổ Hùng Vương"),
    ((4, 29), (5, 5), "30/4 và 1/5"), ((8, 28), (9, 5), "Quốc khánh"), ((11, 20), (11, 28), "Ngày Văn hóa Việt Nam"),
)  # fmt: skip


def number(value: float) -> str:
    """1234.5 -> "1.234,5"."""
    text = f"{value:,.1f}".removesuffix(".0")
    return text.translate(str.maketrans(",.", ".,"))


class WrappedCompanyBusiness(BaseBusiness[PersonYear]):
    """Built once for everybody; every question about one person is then a lookup."""

    def __init__(self, people: list[PersonYear]) -> None:
        self.people = people
        newest = max((p.days[-1].day for p in people if p.days), default=date.min)
        self.here = [
            p for p in people
            if len(p.usual) >= WRAPPED_MIN_DAYS and p.paired[-1].day >= newest - timedelta(days=WRAPPED_GONE_DAYS)
        ]  # fmt: skip
        self.sorted = {name: sorted(metric(p) for p in self.here) for name, metric in METRICS.items()}
        self.teams = self._teams()
        self.team_order = {
            name: sorted(self.teams, key=lambda unit: (-mean(metric(p) for p in self.teams[unit]), unit))
            for name, metric in METRICS.items()
        }
        self.came: dict[date, list[int]] = {}
        self.left: dict[date, list[int]] = {}
        for p in people:
            for d in p.paired:
                self.came.setdefault(d.day, []).append(d.seen_in)
                self.left.setdefault(d.day, []).append(d.seen_out)
        for times in (*self.came.values(), *self.left.values()):
            times.sort()
        self.trait_spread = {
            key: (mean(shares), pstdev(shares) or 1)
            for key in ("ga", "cu", "dongho", "tho", "ong", "meo")
            if (shares := [p.traits[key] / len(p.usual) for p in self.here])
        }

    def _teams(self) -> dict[Unit, list[PersonYear]]:
        """Everybody belongs to their smallest unit; a unit of one or two people joins the unit above it."""
        teams: dict[Unit, list[PersonYear]] = {}
        for p in self.here:
            if p.path:
                teams.setdefault(p.path, []).append(p)
        for depth in range(max(map(len, teams), default=0), 1, -1):
            for unit in [u for u, members in teams.items() if len(u) == depth and len(members) < WRAPPED_MIN_TEAM]:
                teams.setdefault(unit[:-1], []).extend(teams.pop(unit))
        return {unit: members for unit, members in teams.items() if len(members) >= WRAPPED_MIN_TEAM}

    # ---------------------------------------------------------------- the day somebody came first / left last

    def earliest(self, p: PersonYear) -> dict[str, Any]:
        d = min(p.paired, key=lambda d: (d.seen_in, d.day))
        return {"time": clock(d.seen_in), "date": d.day.isoformat(), "before": bisect_left(self.came[d.day], d.seen_in)}

    def latest(self, p: PersonYear) -> dict[str, Any]:
        day_shifts = [d for d in p.paired if d.plan[1] <= 24 * 60] or p.paired  # a night shift always ends "late"
        d = max(day_shifts, key=lambda d: (d.seen_out, d.day))
        left = self.left[d.day]
        return {
            "time": clock(d.seen_out),
            "date": d.day.isoformat(),
            "after": len(left) - bisect_right(left, d.seen_out),
        }

    def top_percent(self, p: PersonYear, name: str) -> int:
        """1 = nobody does it more. People with the same value share the better place."""
        values, mine = self.sorted[name], METRICS[name](p)
        if not values:
            return 1
        return max(1, min(100, round((len(values) - bisect_right(values, mine)) / len(values) * 100)))

    def character(self, p: PersonYear) -> dict[str, Any] | None:
        """What this person does much more often than the others, not what everybody does."""
        if not p.usual or not self.trait_spread:
            return None
        shown = [key for key, days in p.traits.items() if days]
        if not shown:
            return None

        def stands_out(key: str) -> float:
            average, spread = self.trait_spread[key]
            return (p.traits[key] / len(p.usual) - average) / spread

        best = max(shown, key=stands_out)
        return {"key": best, "days": p.traits[best]}

    def buddy(self, p: PersonYear) -> dict[str, Any] | None:
        """Same mean and median of coming and leaving; the closest one when nobody is equal."""
        if p.typical_in is None:
            return None

        def gaps(o: PersonYear) -> tuple[int, int, int, int]:
            return (
                abs(o.typical_in - p.typical_in), abs(o.typical_out - p.typical_out),
                abs(o.mean_in - p.mean_in), abs(o.mean_out - p.mean_out),
            )  # fmt: skip

        others = [(sum(gaps(o)), o.code, o) for o in self.here if o.code != p.code]
        if not others:
            return None
        _, _, other = min(others, key=lambda item: item[:2])
        gap_in, gap_out, *_ = gaps(other)
        if max(gap_in, gap_out) > WRAPPED_BUDDY_MINUTES:
            return None
        return {"name": other.name, "gapIn": gap_in, "gapOut": gap_out}

    # ---------------------------------------------------------------- team

    def team(self, p: PersonYear) -> tuple[dict[str, Any] | None, list[str] | None]:
        """The team pages and the two wrong answers of the quiz; None when the person is in no ranked team."""
        unit = next((u for u, members in self.teams.items() if any(m.code == p.code for m in members)), None)
        if unit is None:
            return None, None
        members = sorted(self.teams[unit], key=lambda m: m.code)

        def place(metric: Metric) -> int:
            return 1 + sum(metric(m) > metric(p) for m in members)

        def shown(m: PersonYear, value: str) -> dict[str, Any]:
            return {"name": m.name, "value": value, "me": m.code == p.code}

        full = max(members, key=lambda m: m.full_days)
        early, late = max(members, key=lambda m: m.before), max(members, key=lambda m: m.after)
        hard = max(members, key=lambda m: m.hours)
        # per day at work: whoever was ill or on leave is not "lazy"
        lazy = min(members, key=lambda m: (round(m.hours_a_day, 1), -m.late_days))
        facts = {
            "name": unit[-1], "teams": len(self.teams), "size": len(members),
            "rank": {name: order.index(unit) + 1 for name, order in self.team_order.items()},
            "best": {
                "full": shown(full, f"{full.full_days} ngày"), "early": shown(early, clock(early.typical_in)),
                "late": shown(late, clock(late.typical_out)), "hard": shown(hard, f"{number(round(hard.hours))} giờ"),
                "lazy": shown(lazy, f"{number(lazy.hours_a_day)} giờ"),
            },
            "me": {
                "early": place(METRICS["early"]), "full": place(lambda m: m.full_days), "hours": place(lambda m: m.hours),
            },
        }  # fmt: skip
        wrong = sorted(
            (m for m in members if m.code != full.code), key=lambda m: (m.code == p.code, -m.full_days, m.code)
        )
        names = [name for name in dict.fromkeys(m.name for m in wrong) if name != full.name][:2]
        return facts, names if len(names) == 2 else None

    # ---------------------------------------------------------------- company

    def company_hours(self) -> int:
        return round(sum(p.hours for p in self.people))

    def holidays(self) -> dict[str, Any] | None:
        """Working days HR marked as a public holiday for most of the people of that day."""
        marked: Counter[date] = Counter()
        present: Counter[date] = Counter()
        for p in self.people:
            for d in p.days:
                present[d.day] += 1
                marked[d.day] += WrappedPersonBusiness.is_holiday(d)
        days = sorted(day for day, count in marked.items() if count * 2 > present[day])
        names = Counter(self._holiday_name(day) for day in days)
        return {"days": len(days), "list": [{"name": n, "days": c} for n, c in names.items()]} if days else None

    @staticmethod
    def _holiday_name(day: date) -> str:
        key = (day.month, day.day)
        return next((name for first, last, name in HOLIDAYS if first <= key <= last), "Ngày lễ khác")
