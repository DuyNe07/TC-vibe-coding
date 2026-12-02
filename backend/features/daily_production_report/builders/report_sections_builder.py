"""Unit numbers -> the 6 report sections with display-ready tables (BR-56, BR-58, Screen 3 of section 8).

Reused by Screen 3, Screen 4, the mail body and the Excel export.
"""

from collections.abc import Callable, Mapping
from decimal import Decimal

from backend.core.base import BaseBuilder
from backend.features.daily_production_report.builders.number_format import (
    EMPTY,
    hours,
    money,
    number,
    pct,
    pct0,
    pct2,
    plain,
)
from backend.features.daily_production_report.constants import SECTION_NAMES, SEWING_UNITS, SPINNING_UNITS, UNIT_BY_CODE
from backend.features.daily_production_report.dto.report_dto import ReportSectionDTO, ReportTableDTO
from backend.features.daily_production_report.models.enums import UnitCode
from backend.features.daily_production_report.models.report_data import ReportTexts, UnitReportData

Fmt = Callable[[Decimal | None], str]
MACHINE_COLUMNS = ["Machine type", "Number of mc", "Actual operation (mc)", "Percentage %"]


def actual(data: UnitReportData, key: str, fmt: Fmt = number) -> str:
    """An entered / produced number; shows the state text ("Not submitted"...) when the unit has no numbers."""
    return data.state or fmt(data.metrics.get(key))


def target(data: UnitReportData, key: str, fmt: Fmt = number) -> str:
    return fmt(data.metrics.get(key))


def ratio(data: UnitReportData, key: str, fmt: Fmt = pct) -> str:
    return EMPTY if data.state else fmt(data.metrics.get(key))


class ReportSectionsBuilder(BaseBuilder[list[ReportSectionDTO]]):
    def __init__(self, units: Mapping[UnitCode, UnitReportData], texts: ReportTexts) -> None:
        self.units = units
        self.texts = texts

    def view(self, unit_code: UnitCode) -> UnitReportData:
        return self.units.get(unit_code) or UnitReportData(unit_code=unit_code, state="Not submitted")

    def build(self) -> list[ReportSectionDTO]:
        tables = {
            1: self._knitting(),
            2: self._weaving(),
            3: self._dyeing(),
            4: self._sewing(),
            5: self._spinning(),
            6: self._dyeing_dn(),
        }
        return [
            ReportSectionDTO(
                number=number_,
                name=name,
                heading=self.texts.headings.get(number_, f"{number_}/ {name}"),
                tables=tables[number_],
                note=self.texts.notes.get(number_, ""),
                note_edited=self.texts.notes_edited.get(number_, False),
            )
            for number_, name in SECTION_NAMES.items()
        ]

    def _knitting(self) -> list[ReportTableDTO]:
        hcm, dn = self.view(UnitCode.KNIT_HCM), self.view(UnitCode.KNIT_DN)
        output_rows = [
            ["Inside – Sale order", "inside_sale_kg"],
            ["Inside – Processing order", "inside_processing_kg"],
            ["Outside – Outsourcing", "outside_kg"],
        ]
        hcm_output = [
            [label, target(hcm, f"target__{k}"), actual(hcm, k), ratio(hcm, f"pct__{k}")] for label, k in output_rows
        ]
        hcm_output.append(["Total", target(hcm, "target_total"), actual(hcm, "actual_total"), ratio(hcm, "pct_total")])

        def machine(label: str, key: str) -> list[str]:
            return [label, target(hcm, f"target__{key}"), actual(hcm, key), ratio(hcm, f"pct__{key}")]

        hcm_machines = [
            machine("Single mc", "single_running"),
            machine("Double mc", "double_running"),
            ["Total Knitting mc", target(hcm, "mc_knitting"), actual(hcm, "run_knitting"), ratio(hcm, "pct_knitting")],
            machine("Yoko mc", "yoko_running"),
        ]
        return [
            ReportTableDTO(
                title="*Knitting HCM",
                columns=["Output quantity category", "Target output (kg)", "Actual output (kg)", "Percentage %"],
                rows=hcm_output,
            ),
            ReportTableDTO(columns=MACHINE_COLUMNS, rows=hcm_machines),
            ReportTableDTO(
                title="*Knitting ĐN",
                columns=["Target output (met)", "Actual output (met)", "Percentage %"],
                rows=[[target(dn, "target__output_m"), actual(dn, "output_m"), ratio(dn, "pct__output_m")]],
            ),
            ReportTableDTO(
                columns=MACHINE_COLUMNS,
                rows=[
                    [
                        "Warp Knit + Circular Knit",
                        target(dn, "target__machines_running"),
                        actual(dn, "machines_running"),
                        ratio(dn, "pct__machines_running"),
                    ]
                ],
            ),
        ]

    def _weaving(self) -> list[ReportTableDTO]:
        w = self.view(UnitCode.WEAVING)
        output = [
            "Weaving HCM (met)",
            target(w, "target__output_m"),
            actual(w, "output_m"),
            ratio(w, "pct__output_m"),
            actual(w, "a_grade_m"),
            ratio(w, "pct__a_grade_m"),
        ]
        machines = [
            [factory, label, target(w, f"target__{key}"), actual(w, key), ratio(w, f"pct__{key}")]
            for factory, label, key in (
                ("Weaving HCM", "Loom", "loom_running"),
                ("", "Twisting machine", "twisting_running"),
                ("", "Sizing machine", "sizing_running"),
            )
        ]
        return [
            ReportTableDTO(
                columns=[
                    "Factory",
                    "Target Output",
                    "Production output",
                    "% Achieve",
                    "Quantity (A grade)",
                    "% Rate A",
                ],
                rows=[output],
            ),
            ReportTableDTO(
                columns=["Factory", "Machines", "Number of machines", "Actual operation", "Percentage"], rows=machines
            ),
        ]

    def _dyeing(self) -> list[ReportTableDTO]:
        d = self.view(UnitCode.DYE_HCM)
        rows = [
            [label, target(d, f"target__{key}"), actual(d, key), ratio(d, f"pct__{key}", pct0)]
            for label, key in (
                ("Dyeing production", "dyeing_kg"),
                ("Pre-setting Tenter", "presetting_kg"),
                ("Finish Tenter", "finishing_kg"),
                ("Inbound warehouse (finish fabric) - Sales order", "inbound_sales_kg"),
            )
        ]
        rows += [
            ["Processing order", "", actual(d, "inbound_processing_kg"), ""],
            ["Re-dye ratio %", "", actual(d, "redye_pct", pct), ""],
            ["Dyeing workshop (by time)", "", actual(d, "workshop_time_pct", pct0), ""],
        ]
        return [ReportTableDTO(columns=["Factory", "Target (kg)", "Actual (kg)", "%"], rows=rows)]

    def _sewing(self) -> list[ReportTableDTO]:
        vl = self.view(UnitCode.SEW_XM1VL)
        columns = [
            "Item",
            *(UNIT_BY_CODE[unit].mail_name for unit in SEWING_UNITS[:3]),
            f"XM1 (VL) {plain(vl.metrics.get('old_lines'))} old lines",
            f"XM1 (VL) {plain(vl.metrics.get('new_lines'))} new lines",
        ]
        # (label, key, format, kind) kind: a = actual, r = ratio, c = common to XM1 VL, o = XM1 VL old column only
        lines: tuple[tuple[str, str, Fmt, str], ...] = (
            ("Actual MO – full day", "mo_full_day_usd", money, "a"),
            ("Working hours (hour)", "working_hours", hours, "a"),
            ("Target MO – Convert to 8h", "target_mo_8h_usd", money, "c"),
            ("MO – Convert to 8h", "mo_8h", money, "a"),
            ("%", "pct_mo", pct0, "r"),
            ("Output target by SMV (pcs)", "output_target_pcs", number, "a"),
            ("Output quantity (pcs)", "output_pcs", number, "a"),
            ("Efficiency %", "pct__output_pcs", pct0, "r"),
            ("Target cutting (pcs)", "cutting_target_pcs", number, "o"),
            ("Actual cutting (pcs)", "cutting_actual_pcs", number, "o"),
            ("% Cutting achieved", "pct__cutting_actual_pcs", pct0, "or"),
            ("% Matching style", "matching_style_pct", pct, "a"),
            ("Direct Sewers (people)", "direct_sewers", number, "a"),
        )
        rows = []
        for label, key, fmt, kind in lines:
            row = [label]
            for unit in SEWING_UNITS[:3]:
                view = self.view(unit)
                row.append(ratio(view, key, fmt) if "r" in kind else actual(view, key, fmt))
            for prefix in ("old_", "new_"):
                if "o" in kind and prefix == "new_":
                    row.append("")
                    continue
                line_key = key if kind[0] in "co" else _line_key(key, prefix)
                row.append(ratio(vl, line_key, fmt) if "r" in kind else actual(vl, line_key, fmt))
            rows.append(row)
        return [ReportTableDTO(columns=columns, rows=rows)]

    def _spinning(self) -> list[ReportTableDTO]:
        rows = []
        for unit in SPINNING_UNITS:
            s = self.view(unit)
            rows.append(
                [
                    UNIT_BY_CODE[unit].mail_name,
                    "Spinning Machine",
                    target(s, "mc_spinning"),
                    actual(s, "spinning_closed"),
                    ratio(s, "run_spinning", number),
                    actual(s, "spinning_output_kg"),
                    target(s, "target__inbound_kg"),
                    actual(s, "inbound_kg"),
                    ratio(s, "pct__inbound_kg"),
                ]
            )
            rows.append(
                [
                    "",
                    "MVS Machine",
                    target(s, "mc_mvs"),
                    actual(s, "mvs_closed"),
                    ratio(s, "run_mvs", number),
                    actual(s, "mvs_output_kg"),
                    "",
                    "",
                    "",
                ]
            )
        columns = [
            "Factory",
            "Machine",
            "Total Machine",
            "Closed Machine",
            "Operated Machine",
            "Daily Output (kg)",
            "Inbound Target",
            "Inbound Actual",
            "% Achieve",
        ]
        return [ReportTableDTO(columns=columns, rows=rows)]

    def _dyeing_dn(self) -> list[ReportTableDTO]:
        d = self.view(UnitCode.DYE_DN)
        rows = [
            [label, target(d, f"target__{key}"), actual(d, key), ratio(d, f"pct__{key}")]
            for label, key in (
                ("Dyeing output", "dyeing_yds"),
                ("Production inspection", "inspection_yds"),
                ("Inbound warehouse", "inbound_yds"),
            )
        ]
        rows += [
            ["Re-dye %", "", actual(d, "redye_pct", pct2), ""],
            [f"Defect % (target {plain(d.metrics.get('target_defect_pct'))}%)", "", actual(d, "defect_pct", pct2), ""],
        ]
        return [ReportTableDTO(columns=["Factory", "Max Capacity (yds)", "Actual (yds)", "%"], rows=rows)]


def _line_key(key: str, prefix: str) -> str:
    """XM1 VL key of one line group: ``mo_8h`` -> ``old_mo_8h``; ``pct__output_pcs`` -> ``pct__old_output_pcs``."""
    if key.startswith("pct__"):
        return f"pct__{prefix}{key.removeprefix('pct__')}"
    return f"{prefix}{key}"
