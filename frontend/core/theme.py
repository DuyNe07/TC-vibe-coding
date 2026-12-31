"""The little CSS the native theme (.streamlit/config.toml [theme]) cannot express. Applied once per run by AppShell.

Features must not inject global CSS.
"""

import streamlit as st

# The one brand mark: four threads in the colours of the TC logo under every page title.
THREADS = "#224086 0 25%, #25AAE1 25% 50%, #119C4A 50% 75%, #F79521 75% 100%"
# Streamlit's top bar (logo when the sidebar is closed, ⋮ menu) is fixed: every page starts below it.
TOP_BAR = "3.75rem"
LINE = "#C9D3E3"  # ruled_grid(): darker than the border of a panel, the lines have to be seen

_CSS = f"""
<style>
  .block-container {{ padding-top: calc({TOP_BAR} + 1rem); padding-bottom: 1rem; max-width: 1400px; }}
  .st-key-tc-page-header {{ border-style: solid; border-width: 0 0 3px 0;
                            border-image: linear-gradient(90deg, {THREADS}) 1; padding-bottom: .4rem; }}
  /* align_text(): the variables are inherited, so the nearest container decides */
  [class*="st-key-tc-text-left-"] {{ --tc-text: left; --tc-flex: flex-start; }}
  [class*="st-key-tc-text-center-"] {{ --tc-text: center; --tc-flex: center; }}
  [class*="st-key-tc-text-right-"] {{ --tc-text: right; --tc-flex: flex-end; }}
  [class*="st-key-tc-text-"] :is(input, textarea) {{ text-align: var(--tc-text); }}
  [class*="st-key-tc-text-"] :is([data-testid="stDateInput"] [role="group"],
    [data-testid="stTimeInput"] [role="group"], [data-testid="stMultiSelectTagsContainer"]) {{
    justify-content: var(--tc-flex); }}
  [class*="st-key-tc-text-"] :is([data-testid^="stBase"], [data-testid$="Button"]),
  [class*="st-key-tc-text-"] :is([data-testid^="stBase"], [data-testid$="Button"]) :is(div, span) {{
    justify-content: var(--tc-flex); text-align: var(--tc-text); }}
  /* ruled_grid(): rows of st.columns as the lines of a calendar, the first row stays in view */
  [class*="st-key-tc-grid-"] {{ border: 1px solid {LINE}; border-radius: .5rem; overflow: clip; }}
  [class*="st-key-tc-grid-"] [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]) {{ gap: 0; }}
  [class*="st-key-tc-grid-"] > * + * {{ border-top: 1px solid {LINE}; }}
  [class*="st-key-tc-grid-"] > :first-child {{ background: #EAF0F8; position: sticky; top: 0; z-index: 5; }}
  [class*="st-key-tc-grid-"] [data-testid="stColumn"] {{ padding: .4rem .5rem; min-width: 0; }}
  [class*="st-key-tc-grid-"] [data-testid="stColumn"] + [data-testid="stColumn"] {{ border-left: 1px solid {LINE}; }}
  [class*="st-key-tc-grid-"] [data-testid="stColumn"]:has([class*="-tc-tone-today-"]) {{ background: #F1F6FE; }}
  [class*="st-key-tc-grid-"] [data-testid="stColumn"]:has([class*="-tc-tone-off-"]) {{ background: #F5F6F8; }}
  [class*="st-key-tc-grid-"] [class*="-tc-zone-"] {{ min-height: 4.5rem; }}
  /* DragBoard.card(tone=...): a compact card with a coloured edge */
  [class*="-tc-tone-orange-"] {{ --tc-tone: #F79521; }}
  [class*="-tc-tone-blue-"] {{ --tc-tone: #25AAE1; }}
  [class*="-tc-tone-violet-"] {{ --tc-tone: #8A5CC2; }}
  [class*="-tc-tone-green-"] {{ --tc-tone: #119C4A; }}
  [class*="-tc-tone-red-"] {{ --tc-tone: #D64545; }}
  [class*="-tc-tone-gray-"] {{ --tc-tone: #8A94A6; }}
  :is([class*="-tc-card-"], [class*="-tc-locked-"])[class*="-tc-tone-"] {{
    border-left: 3px solid var(--tc-tone); border-radius: .3rem; padding: .2rem .4rem;
    background: color-mix(in srgb, var(--tc-tone) 12%, white); }}
  :is([class*="-tc-card-"], [class*="-tc-locked-"])[class*="-tc-tone-"] [data-testid^="stBase"] {{
    min-height: 0; padding: 0; line-height: 1.35; }}
  :is([class*="-tc-card-"], [class*="-tc-locked-"])[class*="-tc-tone-"] [data-testid^="stBase"],
  :is([class*="-tc-card-"], [class*="-tc-locked-"])[class*="-tc-tone-"] [data-testid^="stBase"] :is(div, span) {{
    justify-content: flex-start; text-align: left; }}
  :is([class*="-tc-card-"], [class*="-tc-locked-"])[class*="-tc-tone-"] [data-testid^="stBase"] p {{
    display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }}
  /* BasePage.corner: one fact about the whole page, right of the title */
  .st-key-tc-page-header {{ position: relative; }}
  .st-key-tc-page-corner {{ position: absolute; right: 0; bottom: 2.1rem; width: auto; }}
  @media (max-width: 1100px) {{ .st-key-tc-page-corner {{ position: static; }} }}
  /* day_calendar.py: the colour of a tile is the state of the day */
  .tc-days {{ font-variant-numeric: tabular-nums; container-type: inline-size; }}
  .tc-days :is(ol, ul, dl, dd) {{ list-style: none; margin: 0; padding: 0; }}
  .tc-days li {{ margin: 0; min-width: 0; }}
  .tc-day-good {{ --tc-fill: #DDF3E5; --tc-ink: #0B6331; --tc-dot: #2F9E62; }}
  .tc-day-short {{ --tc-fill: #FFEDB8; --tc-ink: #6F4B00; --tc-dot: #EFB321; }}
  .tc-day-missing {{ --tc-fill: #FBD3D0; --tc-ink: #9B1C1C; --tc-dot: #D64545; }}
  .tc-day-leave {{ --tc-fill: #DBF1FC; --tc-ink: #0A5F83; --tc-dot: #4DB8E8; }}
  .tc-day-holiday {{ --tc-fill: #EAE3F7; --tc-ink: #57359A; --tc-dot: #8A5CC2; }}
  .tc-day-off {{ --tc-fill: #F2F4F8; --tc-ink: #5B677A; }}
  .tc-day-empty {{ --tc-fill: #FAFBFD; --tc-ink: #5B677A; }}
  .tc-days-legend {{ display: flex; flex-wrap: wrap; gap: .3rem 1.4rem; padding: .2rem 0 .9rem !important; }}
  .tc-days-legend li {{ display: flex; align-items: center; gap: .4rem; font-size: .93rem; }}
  .tc-days-legend li::before {{ content: ""; width: .8rem; height: .8rem; border-radius: .25rem; background: var(--tc-dot); }}
  .tc-days-legend b {{ font-weight: 700; }}
  .tc-days-head, .tc-days-month, .tc-days-week {{ display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: .4rem; }}
  .tc-days-head {{ font-size: .87rem; font-weight: 500; color: #5B677A; padding-bottom: .35rem; }}
  .tc-days-head span {{ padding-left: .7rem; }}
  .tc-day {{ display: flex; flex-direction: column; background: var(--tc-fill); border-radius: .5rem; padding: .55rem .7rem; }}
  .tc-day.tc-day-blank {{ background: none; }}
  .tc-day > time {{ color: var(--tc-ink); font-weight: 600; }}
  .tc-day > b {{ color: var(--tc-ink); font-weight: 600; line-height: 1.25; }}
  .tc-days-month time :is(em, small) {{ font-style: normal; }}
  .tc-day-quiet {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }}
  .tc-days-month .tc-day {{ min-height: 5.4rem; position: relative; }}
  .tc-days-month time {{ font-size: 1.2rem; line-height: 1.2; margin-bottom: auto; }}
  .tc-days-month time small.tc-day-month {{ font-size: .87rem; font-weight: 500; }}
  @container (min-width: 640.02px) {{ /* the column says the weekday, the 1st says the month: kept for screen readers */
    .tc-days-month time :is(em, small:not(.tc-day-month)) {{ position: absolute; width: 1px; height: 1px; overflow: hidden;
                                                             clip-path: inset(50%); }}
  }}
  .tc-days-month :is(.tc-day-off, .tc-day-empty) > time {{ font-weight: 400; }}
  .tc-days-month .tc-day > :is(b, span) {{ font-size: .87rem; }}
  .tc-days-week .tc-day {{ min-height: 15rem; padding: .8rem .9rem; }}
  .tc-days-week time {{ font-size: .93rem; font-weight: 500 !important; }}
  .tc-days-week time em {{ display: block; font-style: normal; font-size: 1.07rem; font-weight: 600; }}
  .tc-days-week dl {{ margin-top: .9rem; }}
  .tc-days-week dt {{ font-size: .87rem; color: var(--tc-ink); }}
  .tc-days-week dd {{ font-size: 1.45rem; font-weight: 600; line-height: 1.25; margin-bottom: .35rem; }}
  .tc-days-week .tc-day > b {{ margin-top: auto; }}
  @container (max-width: 640px) {{
    .tc-days-head, .tc-day.tc-day-blank {{ display: none; }}
    .tc-days-month, .tc-days-week {{ grid-template-columns: minmax(0, 1fr); gap: .3rem; }}
    .tc-days-month .tc-day, .tc-days-week .tc-day {{ display: grid; grid-template-columns: 8.5rem 1fr auto; align-items: center;
                                                     column-gap: .8rem; min-height: 2.6rem; padding: .45rem .8rem; }}
    .tc-days-month time, .tc-days-week time, .tc-days-week time em {{ font-size: 1rem; margin: 0; }}
    .tc-days-week time em {{ display: inline; }}
    .tc-days-month time :is(small, small.tc-day-month) {{ font-size: inherit; font-weight: inherit; }}
    .tc-days-month .tc-day > span {{ grid-area: 1 / 2; font-size: 1rem; }}
    .tc-days-month .tc-day > b, .tc-days-week .tc-day > b {{ grid-area: 1 / 3; margin: 0; }}
    .tc-days-week dl {{ grid-area: 1 / 2; display: flex; gap: .35rem; margin: 0; }}
    .tc-days-week dt {{ display: none; }}
    .tc-days-week dd {{ font-size: 1rem; font-weight: 400; margin: 0; }}
    .tc-days-week dd + dt + dd::before {{ content: "– "; }}
  }}
</style>
"""


def apply_theme() -> None:
    st.html(_CSS)
