"""A chart as a PNG picture for a mail (``MailContent.add_chart``): the screens draw interactive charts in the
browser (frontend), a mail needs a still picture drawn on the server."""

from collections.abc import Mapping, Sequence
from io import BytesIO
from typing import Any, Final

from matplotlib.figure import Figure  # no pyplot: no global state, safe in the scheduler thread

from backend.core.config import get_settings
from backend.core.exceptions import InvalidInputError

SERIES_COLORS: Final[tuple[str, ...]] = ("#224086", "#25AAE1", "#119C4A", "#F79521", "#8E5BB5", "#6B7280")
KINDS: Final[tuple[str, ...]] = ("bar", "line")


def chart_png(
    rows: Sequence[Mapping[str, Any]], *, x: str, y: str | Sequence[str], kind: str = "bar", title: str = ""
) -> bytes:
    """Draw ``rows`` (list of dicts) as a bar or line chart: ``x`` = the category / date column, ``y`` = one value
    column or several (one series each, at most 6). Big data is trimmed like the charts on screen:
    ``APP_CHART_MAX_CATEGORIES`` bars, ``APP_CHART_MAX_POINTS`` points."""
    if kind not in KINDS:
        raise InvalidInputError(f"Chart kind {kind!r} is not supported in a mail: use {' or '.join(KINDS)}.")
    series = ([y] if isinstance(y, str) else list(y))[: len(SERIES_COLORS)]
    settings = get_settings()
    limit = settings.chart_max_categories if kind == "bar" else settings.chart_max_points
    shown = list(rows[:limit])
    labels = [str(row.get(x, "")) for row in shown]
    figure = Figure(figsize=(8, 4), dpi=110)
    axes = figure.subplots()
    width = 0.8 / max(len(series), 1)
    for index, (name, color) in enumerate(zip(series, SERIES_COLORS, strict=False)):
        values = [float(row.get(name) or 0) for row in shown]
        if kind == "bar":
            axes.bar([i + index * width for i in range(len(shown))], values, width=width, label=name, color=color)
        else:
            axes.plot(range(len(shown)), values, marker="o", markersize=3, label=name, color=color)
    offset = width * (len(series) - 1) / 2 if kind == "bar" else 0
    step = max(len(shown) // 15, 1)  # at most ~15 labels on the axis
    axes.set_xticks([i + offset for i in range(0, len(shown), step)], labels[::step], rotation=30, ha="right")
    hidden = len(rows) - len(shown)
    axes.set_title(title + (f" ({len(shown)} mục đầu, còn {hidden})" if hidden else ""))
    axes.grid(axis="y", alpha=0.3)
    axes.spines[["top", "right"]].set_visible(False)
    if len(series) > 1:
        axes.legend(frameon=False)
    figure.tight_layout()
    buffer = BytesIO()
    figure.savefig(buffer, format="png")
    return buffer.getvalue()
