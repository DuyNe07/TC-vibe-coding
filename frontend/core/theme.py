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
</style>
"""


def apply_theme() -> None:
    st.html(_CSS)
