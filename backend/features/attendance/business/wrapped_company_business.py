"""BR-12, BR-13: one employee among the others - company, team, the person met most often at the machine."""

from bisect import bisect_left, bisect_right
from collections import Counter
from collections.abc import Callable
from datetime import date, timedelta
from functools import cached_property
from itertools import combinations, pairwise
from statistics import mean, median, pstdev
from typing import Any

from backend.core.base import BaseBusiness
from backend.features.attendance.business.day_business import DAY
from backend.features.attendance.business.wrapped_person_business import WrappedPersonBusiness, clock
from backend.features.attendance.constants import (
    WRAPPED_BUDDY_MINUTES,
    WRAPPED_GONE_DAYS,
    WRAPPED_JOINED_DAYS,
    WRAPPED_MILESTONES,
    WRAPPED_MIN_DAYS,
    WRAPPED_MIN_TEAM,
    WRAPPED_PULSE_LIMIT,
    WRAPPED_QUIET_SHARE,
    WRAPPED_TRAIT_DAYS,
)
from backend.features.attendance.models.day_result import DayResult
from backend.features.attendance.models.wrapped import PersonYear

Metric = Callable[[PersonYear], float]
Unit = tuple[str, ...]
METRICS: dict[str, Metric] = {"early": lambda p: p.before, "full": lambda p: p.full_share, "late": lambda p: p.after}
SEVEN, TWENTY = 7 * 60, 20 * 60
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
        self.since = min((p.days[0].day for p in people if p.days), default=date.min)
        self.teams = self._teams()
        self.unit_of = {m.code: unit for unit, members in self.teams.items() for m in members}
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
        together = self._days_with_a_teammate()
        self.traits = {
            p.code: p.traits | {"canhcut": together[p.code]} | self._first_and_last(p) for p in people if p.usual
        }
        self.trait_spread: dict[str, tuple[float, float]] = {}
        for key in next(iter(self.traits.values()), {}) if self.here else ():
            shares = [self.traits[p.code][key] / len(p.usual) for p in self.here]
            self.trait_spread[key] = (mean(shares), pstdev(shares) or 1)
        self.reached = self._reached()
        self.records = {p.code: self._records(p) for p in people}
        self.sorted = {
            name: sorted(self.records[p.code][name] for p in self.here)
            for name in next(iter(self.records.values()), {})
        }

    def _first_and_last(self, p: PersonYear) -> dict[str, int]:
        """Days among the first / the last 5 % of everybody at the machine."""

        def edge(times: list[int], from_the_end: bool) -> int:
            place = max(1, len(times) // 20)
            return times[-place] if from_the_end else times[place - 1]

        return {
            "sutu": sum(d.seen_in <= edge(self.came[d.day], False) for d in p.paired),
            "doi": sum(d.seen_out >= edge(self.left[d.day], True) for d in p.paired),
        }

    def _days_with_a_teammate(self) -> Counter[str]:
        """Days somebody of the same team punched in at most 2 minutes apart."""
        found: Counter[str] = Counter()
        for members in self.teams.values():
            days: dict[date, list[tuple[int, str]]] = {}
            for m in members:
                for d in m.paired:
                    days.setdefault(d.day, []).append((d.seen_in, m.code))
            for punches in days.values():
                punches.sort()
                found.update({code for a, b in pairwise(punches) if b[0] - a[0] <= 2 for code in (a[1], b[1])})
        return found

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
        d = self._latest_day(p)
        left = self.left[d.day]
        return {
            "time": clock(d.seen_out),
            "date": d.day.isoformat(),
            "after": len(left) - bisect_right(left, d.seen_out),
        }

    @staticmethod
    def _latest_day(p: PersonYear) -> DayResult:
        day_shifts = [d for d in p.paired if d.plan[1] <= DAY] or p.paired  # a night shift always ends "late"
        return max(day_shifts, key=lambda d: (d.seen_out, d.day))

    @staticmethod
    def longest(p: PersonYear) -> dict[str, Any]:
        """The day with the most time between the two punches."""
        d = max(p.paired, key=lambda d: (d.seen_out - d.seen_in, d.day))
        return {
            "date": d.day.isoformat(), "in": clock(d.seen_in), "out": clock(d.seen_out),
            "minutes": d.seen_out - d.seen_in,
        }  # fmt: skip

    # ---------------------------------------------------------------- numbers to compare with a colleague

    def _reached(self) -> dict[str, dict[int, date]]:
        """Employee code -> hours of work -> the day the total of the year got there."""
        found: dict[str, dict[int, date]] = {}
        for p in self.people:
            total, mine = 0.0, found.setdefault(p.code, {})
            for d in p.days:
                total += d.work_hours + d.overtime_hours
                for goal in WRAPPED_MILESTONES:
                    if total >= goal:
                        mine.setdefault(goal, d.day)
        return found

    @cached_property
    def _queues(self) -> dict[int, list[date]]:
        return {g: sorted(mine[g] for mine in self.reached.values() if g in mine) for g in WRAPPED_MILESTONES}

    def milestones(self, p: PersonYear) -> list[dict[str, Any]]:
        """place = 1 + the people who got there on an earlier day."""
        return [
            {"hours": goal, "date": day.isoformat(), "place": 1 + bisect_left(self._queues[goal], day)}
            for goal, day in self.reached[p.code].items()
        ]

    def badges(self, p: PersonYear) -> list[str]:
        """Names of BADGES in wrapped/records.js."""
        rules = WrappedPersonBusiness
        run, rest, close = rules.streak(p.days), rules.leave(p.days), rules.close_call(p)
        earned = {
            "full100": p.full_days >= 100, "full200": p.full_days >= 200,
            "streak10": bool(run) and run["days"] >= 10, "streak30": bool(run) and run["days"] >= 30,
            "before7": min(d.seen_in for d in p.paired) < SEVEN, "after20": self._latest_day(p).seen_out >= TWENTY,
            "wire": bool(close) and close["seconds"] <= 60, "overtime50": p.overtime >= 50,
            "month200": max(rules.months(p) or [0]) >= 200, "early20": p.early_minutes >= 20 * 60,
            "rest5": bool(rest) and rest["days"] >= 5, "quiet": self.quiet_day(p) is not None,
        }  # fmt: skip
        return [name for name, yes in earned.items() if yes]

    def _records(self, p: PersonYear) -> dict[str, float]:
        """Everything somebody can be ranked by; more is always "better"."""
        run = WrappedPersonBusiness.streak(p.days)
        return {name: metric(p) for name, metric in METRICS.items()} | {
            "earliest": -min(d.seen_in for d in p.paired), "latest": self._latest_day(p).seen_out,
            "streak": run["days"] if run else 0, "overtime": p.overtime, "minutes": p.early_minutes,
            "longest": self.longest(p)["minutes"], "badges": len(self.badges(p)),
        }  # fmt: skip

    def top_percent(self, p: PersonYear, name: str) -> int:
        """100 - this = the share of people who do it less, so a tie is never counted as beaten. 1 is the best."""
        values, mine = self.sorted[name], self.records[p.code][name]
        if not values:
            return 1
        return max(1, min(100, round((len(values) - bisect_left(values, mine)) / len(values) * 100)))

    def character(self, p: PersonYear) -> dict[str, Any] | None:
        """What this person does much more often than the others, not what everybody does."""
        traits = self.traits.get(p.code, {})
        shown = [k for k, days in traits.items() if days >= WRAPPED_TRAIT_DAYS] or [
            k for k, days in traits.items() if days
        ]
        if not shown or not self.trait_spread:
            return None

        def stands_out(key: str) -> float:
            average, spread = self.trait_spread[key]
            return (traits[key] / len(p.usual) - average) / spread

        best = max(shown, key=stands_out)
        return {"key": best, "days": traits[best]}

    def start(self, p: PersonYear) -> dict[str, Any]:
        """The first day at the machine and the place in the queue of that day (people of the same minute share it)."""
        d = p.paired[0]
        joined = (p.days[0].day - self.since).days > WRAPPED_JOINED_DAYS
        return {
            "type": "joined" if joined else "first", "date": d.day.isoformat(), "time": clock(d.seen_in),
            "place": 1 + bisect_left(self.came[d.day], d.seen_in), "of": len(self.came[d.day]),
        }  # fmt: skip

    def quiet_day(self, p: PersonYear) -> dict[str, Any] | None:
        """The emptiest day this person was there all the same."""
        d = min(p.paired, key=lambda d: (len(self.came[d.day]), d.day))
        people = len(self.came[d.day])
        return (
            {"date": d.day.isoformat(), "people": people} if people <= self._usual_crowd * WRAPPED_QUIET_SHARE else None
        )

    @cached_property
    def _usual_crowd(self) -> float:
        return median(len(times) for times in self.came.values())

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
        return {"name": other.name, "team": self._team_name(other), "gapIn": gap_in, "gapOut": gap_out}

    def _team_name(self, p: PersonYear) -> str:
        unit = self.unit_of.get(p.code) or p.path
        return unit[-1] if unit else ""

    # ---------------------------------------------------------------- team

    def team(self, p: PersonYear) -> tuple[dict[str, Any] | None, list[str] | None]:
        """The team pages and the two wrong answers of the quiz; None when the person is in no ranked team."""
        unit = self.unit_of.get(p.code)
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
        facts = {
            "name": unit[-1], "teams": len(self.teams), "size": len(members),
            "rank": {name: order.index(unit) + 1 for name, order in self.team_order.items()},
            "best": {
                "full": shown(full, f"{full.full_days} ngày"), "early": shown(early, clock(early.typical_in)),
                "late": shown(late, clock(late.typical_out)), "hard": shown(hard, f"{number(round(hard.hours))} giờ"),
            },
            "me": {
                "early": place(METRICS["early"]), "full": place(lambda m: m.full_days), "hours": place(lambda m: m.hours),
            },
            "pulse": self._pulse(p, members), "together": self._together(members), "pair": self._pair(p, members),
        }  # fmt: skip
        wrong = sorted(
            (m for m in members if m.code != full.code), key=lambda m: (m.code == p.code, -m.full_days, m.code)
        )
        names = [name for name in dict.fromkeys(m.name for m in wrong) if name != full.name][:2]
        return facts, names if len(names) == 2 else None

    @staticmethod
    def _pulse(p: PersonYear, members: list[PersonYear]) -> dict[str, Any] | None:
        """From the usual minute of the first to the one of the last."""
        order = sorted(members, key=lambda m: (m.typical_in, m.code))
        gap = order[-1].typical_in - order[0].typical_in
        if gap > WRAPPED_PULSE_LIMIT:
            return None
        return {
            "first": {"name": order[0].name, "me": order[0].code == p.code, "time": clock(order[0].typical_in)}, "gap": gap,
            "times": [{"time": clock(m.typical_in), "me": m.code == p.code} for m in order],
        }  # fmt: skip

    @staticmethod
    def _together(members: list[PersonYear]) -> dict[str, Any]:
        there = [{d.day for d in m.days if d.work_hours or d.seen_in is not None} for m in members]
        return {"days": len(set.intersection(*there)), "hours": round(sum(m.hours for m in members))}

    @staticmethod
    def _pair(p: PersonYear, members: list[PersonYear]) -> dict[str, Any] | None:
        """The two members whose usual minutes are the closest."""

        def gaps(pair: tuple[PersonYear, PersonYear]) -> tuple[int, int]:
            a, b = pair
            return abs(a.typical_in - b.typical_in), abs(a.typical_out - b.typical_out)

        a, b = min(combinations(members, 2), key=lambda pair: (sum(gaps(pair)), pair[0].code, pair[1].code))
        gap_in, gap_out = gaps((a, b))
        if max(gap_in, gap_out) > WRAPPED_BUDDY_MINUTES:
            return None
        if b.code == p.code:
            a, b = b, a
        return {"names": [a.name, b.name], "me": a.code == p.code, "gapIn": gap_in, "gapOut": gap_out}

    # ---------------------------------------------------------------- company

    def company(self) -> dict[str, Any]:
        """The same for everybody: what all the years add up to."""
        return {
            "hours": self.company_hours(), "people": len(self.people), "since": self.since.isoformat(),
            "punches": sum((d.seen_in is not None) + (d.seen_out is not None) for p in self.people for d in p.days),
            "earlyMinutes": sum(p.early_minutes for p in self.people), "rush": self._rush(),
        }  # fmt: skip

    def _rush(self) -> dict[str, Any]:
        """The minute with the most punches of the year, its record on one day, and the shape of the morning."""
        minutes: Counter[int] = Counter()
        records: Counter[tuple[int, date]] = Counter()
        for day, times in self.came.items():
            minutes.update(t % DAY for t in times)
            records.update((t, day) for t in times)
        (_, day), people = max(records.items(), key=lambda item: (item[1], item[0][1]))
        bins = [sum(minutes[t] for t in range(start, start + 5)) for start in range(6 * 60, 9 * 60, 5)]
        return {
            "time": clock(max(minutes, key=lambda t: (minutes[t], -t))), "people": people, "date": day.isoformat(),
            "bins": bins,
        }  # fmt: skip

    def company_hours(self) -> int:
        return round(sum(p.hours for p in self.people))

    @cached_property
    def holiday_dates(self) -> list[date]:
        """Working days HR marked as a public holiday for most of the people of that day."""
        marked: Counter[date] = Counter()
        present: Counter[date] = Counter()
        for p in self.people:
            for d in p.days:
                present[d.day] += 1
                marked[d.day] += WrappedPersonBusiness.is_holiday(d)
        return sorted(day for day, count in marked.items() if count * 2 > present[day])

    def holidays(self) -> dict[str, Any] | None:
        days = self.holiday_dates
        names = Counter(self._holiday_name(day) for day in days)
        return {"days": len(days), "list": [{"name": n, "days": c} for n, c in names.items()]} if days else None

    @staticmethod
    def _holiday_name(day: date) -> str:
        key = (day.month, day.day)
        return next((name for first, last, name in HOLIDAYS if first <= key <= last), "Ngày lễ khác")
