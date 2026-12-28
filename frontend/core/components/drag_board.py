"""Drag and drop like Trello: ordinary Streamlit containers become cards that are dragged from zone to zone.

    board = DragBoard(self.key("plan"))              # inside ``ruled_grid`` it looks like a calendar
    for column, day in zip(st.columns(5), days, strict=True):
        with column, board.zone(day.isoformat(), border=True, height="stretch"):
            for task in tasks[day]:
                with board.card(task.id, locked=not task.can_edit, border=True):
                    st.markdown(task.title)          # any widget: buttons and tick boxes keep working
    drop = board.dropped()                           # after everything is drawn; None = nothing was dropped
    if drop:
        feature.move_task(MoveTaskRequest(task_id=drop.card, day=drop.zone))
        st.rerun()

The board only reports the drop: the page calls its controller, the backend decides, the next run shows the result.
Mouse only (native browser dragging): always keep another way to do the same (a button, a date field) for keyboards
and touch screens.
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Literal

import streamlit as st

_CSS = """
[class*="-tc-card-"] { cursor: grab; }
.tc-dragging { opacity: .4; }
.tc-drop-here { outline: 2px dashed var(--tc-drag-color); outline-offset: -2px; }
.tc-drop-before { box-shadow: 0 -3px 0 0 var(--tc-drag-color); }
"""

# Listens on the document, not on the cards: Streamlit replaces their elements on every run.
_JS = """
export default function ({ data, parentElement, setTriggerValue }) {
  parentElement.tcListeners?.abort();
  const listeners = (parentElement.tcListeners = new AbortController());
  const color = getComputedStyle(parentElement).getPropertyValue("--st-primary-color");  // only known in here
  document.documentElement.style.setProperty("--tc-drag-color", color || "currentColor");
  const on = (name, act) => document.addEventListener(name, act, { signal: listeners.signal });
  const find = (node, known) => {
    for (let el = node instanceof Element ? node : node?.parentElement; el; el = el.parentElement)
      for (const name of el.classList) if (Object.hasOwn(known, name)) return { el, ...known[name] };
    return null;
  };
  const unmark = () =>
    document.querySelectorAll(".tc-drop-here, .tc-drop-before").forEach((el) =>
      el.classList.remove("tc-drop-here", "tc-drop-before"));
  let card = null;

  const target = (event) => {
    const zone = card && find(event.target, data.zones);
    if (!zone || zone.group !== card.group || (zone.id === card.zone && !data.sortable)) return null;
    const over = data.sortable ? find(event.target, data.cards) : null;
    return { zone, before: over && over.zone === zone.id ? over : null };
  };

  on("mousedown", (event) => {
    if (event.button !== 0 || event.target.closest?.("input, textarea, select, [contenteditable=true]")) return;
    const found = find(event.target, data.cards);
    if (!found) return;
    getSelection()?.removeAllRanges();  // else the browser drags the selected text, not the card
    found.el.draggable = true;
  });
  on("mouseup", (event) => find(event.target, data.cards)?.el.removeAttribute("draggable"));
  on("dragstart", (event) => {
    const found = find(event.target, data.cards);
    if (!found || found.el !== event.target) return;
    card = found;
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", card.id);
    card.el.classList.add("tc-dragging");
  });
  on("dragover", (event) => {
    unmark();
    const place = target(event);
    if (!place) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    (place.before ?? place.zone).el.classList.add(place.before ? "tc-drop-before" : "tc-drop-here");
  });
  on("drop", (event) => {
    const place = target(event);
    if (!place) return;
    event.preventDefault();
    if (place.before?.id !== card.id)
      setTriggerValue("drop", { card: card.id, zone: place.zone.id, before: place.before?.id ?? null });
  });
  on("dragend", () => {
    unmark();
    card?.el.removeAttribute("draggable");
    card?.el.classList.remove("tc-dragging");
    card = null;
  });
  return () => listeners.abort();
}
"""

CardTone = Literal["blue", "orange", "violet", "green", "red", "gray"]
ZoneTone = Literal["today", "off"]  # shaded cells of a ruled_grid


@dataclass(frozen=True)
class Drop:
    card: str
    source: str  # the zone it came from
    zone: str  # the zone it was dropped on
    before: str | None = None  # sortable boards: the card it was dropped on, None = at the end


class DragBoard:
    """``sortable``: cards may also be dropped on another card, to change the order inside a zone."""

    def __init__(self, key: str, *, sortable: bool = False) -> None:
        self._key = key
        self._sortable = sortable
        self._zones: dict[str, str] = {}  # zone -> group
        self._cards: dict[str, str] = {}  # card -> zone
        self._classes: dict[str, str] = {}  # zone or card -> the class Streamlit gives to its container
        self._zone: str | None = None
        self._is_empty = True  # the zone being drawn has no card yet

    @contextmanager
    def zone(self, zone_id: str, *, group: str = "", tone: ZoneTone | None = None, **container: Any) -> Iterator[None]:
        """Where cards are dropped (a column, a day). Cards stay among the zones of the same ``group``.
        ``container``: the options of ``st.container``."""
        if self._zone is not None:
            raise ValueError("A zone cannot be inside another zone")
        self._zones[zone_id] = group
        self._zone, self._is_empty = zone_id, True
        try:
            with st.container(key=self._widget_key("zone", zone_id, tone), **container):
                yield
                if self._is_empty and not container.get("border"):
                    st.space("medium")  # Streamlit does not draw an empty container: nowhere to drop
        finally:
            self._zone = None

    @contextmanager
    def card(
        self, card_id: str, *, locked: bool = False, tone: CardTone | None = None, **container: Any
    ) -> Iterator[None]:
        """One card, drawn inside its zone. ``card_id`` is unique on the board; ``locked`` = cannot be dragged.
        ``tone`` = a compact card with a coloured edge."""
        if self._zone is None:
            raise ValueError("Draw the card inside `with board.zone(...)`")
        self._is_empty = False
        if not locked:
            self._cards[card_id] = self._zone
        with st.container(key=self._widget_key("locked" if locked else "card", card_id, tone), **container):
            yield

    def dropped(self) -> Drop | None:
        """Call once, after every zone is drawn. A drop is reported in one run only."""
        zones = {self._classes[f"zone.{z}"]: {"id": z, "group": group} for z, group in self._zones.items()}
        cards = {
            self._classes[f"card.{c}"]: {"id": c, "zone": zone, "group": self._zones[zone]}
            for c, zone in self._cards.items()
        }
        # registered here, not at import: a new Streamlit runtime (every AppTest) starts without components
        mount = st.components.v2.component("tc_drag_board", css=_CSS, js=_JS, isolate_styles=False)
        result = mount(
            key=f"{self._key}.tc-board",
            data={"zones": zones, "cards": cards, "sortable": self._sortable},
            on_drop_change=lambda: None,
        )
        return self._checked(result.get("drop"))

    def _checked(self, value: Any) -> Drop | None:
        """What the browser sent, only when it is possible on the board as it is now."""
        if not isinstance(value, dict):
            return None
        card, zone, before = value.get("card"), value.get("zone"), value.get("before")
        source = self._cards.get(card)
        if source is None or self._zones.get(zone) != self._zones[source]:
            return None
        if zone == source and not self._sortable:
            return None
        return Drop(card=card, source=source, zone=zone, before=before if self._cards.get(before) == zone else None)

    def _widget_key(self, kind: str, name: str, tone: str | None) -> str:
        key = f"{self._key}.tc-{kind}." + (f"tc-tone-{tone}." if tone else "") + name
        self._classes[f"{kind}.{name}"] = "st-key-" + re.sub(r"[^a-zA-Z0-9_-]", "-", key)
        return key
