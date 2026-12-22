"""DTOs, the F-13 sample file and the F-14 Excel report of the department revenue report (extension 2026-12-02);
2026-12-21: F-14 laid out like the department sample (BR-201), F-22 comparison file (BR-204)."""

from collections.abc import Sequence
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.woven_costing.dto.revenue_dto import (
    CompareOcDTO,
    CompareTotalDTO,
    RevenueCompareResponse,
    RevenueDocOptionDTO,
    RevenueLineDTO,
    RevenueMonthDTO,
    RevenueReportResponse,
    RevenueSalesDTO,
    RevenueTotalsDTO,
    RevenueVersionDTO,
    UnitCostsDTO,
)
from backend.features.woven_costing.models.enums import ReportDepartment, ReportType, RequestKind, ReviewStatus
from backend.features.woven_costing.models.revenue_report import (
    MISSING,
    CompareOcRow,
    CompareTotalRow,
    RevenueLine,
    RevenueReport,
    RevenueTotals,
    RevenueView,
    UnitCosts,
)
from backend.shared.file_io import ExcelWriter

COST_LABELS = ("Nhân công", "Khấu hao", "Điện", "Vật tư", "CPQL", "Hóa chất", "Nhiên liệu", "GC ngoài")
COST_FIELDS = ("labor", "depreciation", "power", "material", "overhead", "chemical", "fuel", "outsourcing")


def _costs(value: UnitCosts) -> UnitCostsDTO:
    return UnitCostsDTO(**value.model_dump(), total=value.total)


HT_NO_PRICE = "Hàng HT: nhập đơn giá trong file sản lượng"  # BR-195 (a), same text as the business layer
NGC_SE_NO_PRICE = "Hàng NGC se: nhập đơn giá trong file sản lượng"  # 2026-12-22 (d) BR-213
REVIEWABLE = (ReviewStatus.WAITING.value, ReviewStatus.REJECTED.value)  # BR-197


def _line(line: RevenueLine) -> RevenueLineDTO:
    data = line.model_dump(exclude={"unit", "amount", "file_values"})
    return RevenueLineDTO(**data, unit=_costs(line.unit), amount=_costs(line.amount), priced=line.priced,
                          ht_blocked=line.source == MISSING and line.note in (HT_NO_PRICE, NGC_SE_NO_PRICE))  # fmt: skip


def _outsourcing_split(totals: RevenueTotals, lines: Sequence[RevenueLine]) -> tuple[Decimal, Decimal]:
    """BR-199: (toàn quy trình, công đoạn); computed from the lines so reports stored before 2026-12-21 add up too."""
    full = sum((x.amount.outsourcing for x in lines if x.outsource_scope == "full"), Decimal(0))
    return full, totals.items.outsourcing - full


def _totals(totals: RevenueTotals, lines: Sequence[RevenueLine] = ()) -> RevenueTotalsDTO:
    full, stage = _outsourcing_split(totals, lines)
    return RevenueTotalsDTO(**totals.model_dump(exclude={"items", "outsourcing_full"}), items=_costs(totals.items),
                            grand_total=totals.grand_total, outsourcing_full=full, outsourcing_stage=stage)  # fmt: skip


def version_dto(report: RevenueReport) -> RevenueVersionDTO:
    saved_at = report.saved_at or report.updated_at
    return RevenueVersionDTO(report_type=report.report_type, plan_no=report.plan_no, label=report.label,
                             saved_by_name=report.saved_by_name or report.uploaded_by_name, saved_at=saved_at,
                             grand_total=report.totals.grand_total)  # fmt: skip


class RevenueResponseBuilder(BaseBuilder[RevenueReportResponse]):
    def __init__(
        self,
        report: RevenueReport | None,
        department: ReportDepartment,
        departments: list[ReportDepartment],
        month: int,
        year: int,
        months: Sequence[RevenueReport],
        message: str = "",
        exchange_rate: Decimal | None = None,
        missing_help: dict[int, tuple[str, str, str]] | None = None,
        sales_users: Sequence[tuple[str, str]] = (),
        newly_priced: int = 0,
        view: RevenueView | None = None,
        versions: Sequence[RevenueReport] = (),
        report_rate: Decimal | None = None,
        rate_message: str = "",
    ) -> None:
        self.report, self.department, self.departments = report, department, departments
        self.month, self.year, self.months, self.message = month, year, months, message
        self.exchange_rate = exchange_rate
        if view is not None:  # 2026-12-21: everything computed live in one value
            missing_help, sales_users, newly_priced = view.help, view.sales, view.newly_priced
        self.view = view or RevenueView()
        self.missing_help, self.sales_users, self.newly_priced = missing_help or {}, sales_users, newly_priced
        self.versions, self.report_rate, self.rate_message = versions, report_rate, rate_message

    def _line(self, line: RevenueLine) -> RevenueLineDTO:
        dto = _line(line)
        update: dict[str, object] = {}
        status = self.view.statuses.get(line.no)
        if status is not None:  # BR-197
            update |= {"doc_status": status[0], "review_status": status[1], "can_review": status[1] in REVIEWABLE}
        help_ = self.missing_help.get(line.no)
        if help_ is not None:
            username, name, request_no = help_
            update |= {"suggest_sales_username": username, "suggest_sales_name": name, "open_request_no": request_no}
        docs = self.view.suggestions.get(line.no)
        if docs:  # BR-202: a costsheet without OC may be the one -> "Nhập OC cho phiếu", sales = its creator
            first = docs[0]
            update |= {
                "suggest_kind": RequestKind.ENTER_OC, "suggest_doc_id": first[0],
                "suggest_docs": [RevenueDocOptionDTO(doc_id=d[0], label=d[1], sales_username=d[2], sales_name=d[3])
                                 for d in docs],
                "suggest_reason": "; ".join(f"Có thể là phiếu {d[1]} (chưa ghi OC)" for d in docs),
                "suggest_sales_username": first[2], "suggest_sales_name": first[3],
            }  # fmt: skip
        return dto.model_copy(update=update) if update else dto

    def build(self) -> RevenueReportResponse:
        months = [RevenueMonthDTO(month=r.month, year=r.year, status=r.status, total_revenue=r.totals.grand_total,
                                  locked_by_name=r.locked_by_name, locked_at=r.locked_at) for r in self.months]  # fmt: skip
        base = RevenueReportResponse(department=self.department, departments=self.departments, month=self.month,
                                     year=self.year, months=months, message=self.message,
                                     exchange_rate=self.exchange_rate, newly_priced=self.newly_priced,
                                     sales_users=[RevenueSalesDTO(username=u, name=n) for u, n in self.sales_users],
                                     versions=[version_dto(v) for v in self.versions], report_rate=self.report_rate,
                                     rate_message=self.rate_message)  # fmt: skip
        r = self.report
        if r is None:
            return base
        return base.model_copy(update={
            "exists": bool(r.file_name), "status": r.status, "file_name": r.file_name,
            "uploaded_by_name": r.uploaded_by_name, "exchange_rate": r.exchange_rate,
            "lines": [self._line(x) for x in r.lines], "totals": _totals(r.totals, r.lines),
            "locked_by_name": r.locked_by_name, "locked_at": r.locked_at, "report_type": r.report_type,
            "plan_no": r.plan_no, "label": r.label, "saved_by_name": r.saved_by_name, "saved_at": r.saved_at,
        })  # fmt: skip


class VolumeTemplateBuilder(BaseBuilder[FileDownloadDTO]):
    """F-13 sample file: sheet "Sản lượng" with 2 example rows + "Hướng dẫn"."""

    def build(self) -> FileDownloadDTO:
        empty = dict.fromkeys(COST_LABELS, None)
        rows = [
            {"OC": "KDV10-SX-LO-0826-8188.1", "Mã hàng": "EF29810023", "Sản lượng": 3273, "Số kg": None,
             "Loại hàng": "", "Khách hàng": "", "Quy trình": "", "Nguyên liệu": "", "Cấp màu": "", **empty},
            {"OC": "SHT10-GC-EX-0926-8672.2", "Mã hàng": "SQ00010024SQ21S", "Sản lượng": 531, "Số kg": None,
             "Loại hàng": "HT", "Khách hàng": "3M INNOVATION SINGAPORE PTE LTD", "Quy trình": "Inspection, Packing",
             "Nguyên liệu": "", "Cấp màu": "", **empty, "CPQL": 246.15, "GC ngoài": 12061.46},
            {"OC": "", "Mã hàng": "GC se sợi OE10/2-200T/M", "Sản lượng": 7467.2, "Số kg": None,
             "Loại hàng": "NGC se", "Khách hàng": "", "Quy trình": "SE", "Nguyên liệu": "", "Cấp màu": "", **empty,
             "Nhân công": 6000, "Khấu hao": 2000, "Điện": 2611.8},
        ]  # fmt: skip
        for row in rows:  # 2026-12-22 (d) BR-213: price received of an NGC se row (đ/kg)
            row["Giá nhận GC"] = 11200 if row["Loại hàng"] == "NGC se" else None
        guide = [
            {"Cột": "OC", "Bắt buộc": "Có", "Ghi chú": "Số OC đúng như trên costsheet / phiếu gia công. Một OC nhiều "
                                                       "dòng thì app cộng sản lượng. Xoá 2 dòng ví dụ trước khi dùng."},
            {"Cột": "Sản lượng", "Bắt buộc": "Có", "Ghi chú": "Số mét sản xuất trong tháng (số > 0)."},
            {"Cột": "Mã hàng, Số kg, Loại hàng, Khách hàng, Quy trình, Nguyên liệu, Cấp màu", "Bắt buộc": "Không",
             "Ghi chú": "Để trống thì app lấy theo phiếu Sales. Quy trình / Nguyên liệu / Cấp màu ngành ghi thì app so "
                        "với phiếu (cột Chỗ lệch) và xét cột Nhuộm?. Loại hàng = HT cho hàng HT."},
            {"Cột": ", ".join(COST_LABELS), "Bắt buộc": "Không",
             "Ghi chú": "8 cột đơn giá chỉ điền cho hàng HT (cột Loại hàng = HT) không có phiếu trong app; dòng khác app "
                        "không dùng đơn giá trong file. OC có phiếu thì app luôn lấy theo phiếu."},
            {"Cột": "Giá nhận GC", "Bắt buộc": "Không",
             "Ghi chú": "Chỉ báo cáo ngành Dệt HCM, dòng Loại hàng = NGC se (gia công se): không cần OC, Mã hàng ghi tên "
                        "sợi, Sản lượng là số kg, 8 cột đơn giá là đ/kg, Giá nhận GC là giá nhận gia công đ/kg. Báo cáo "
                        "ngành Nhuộm bỏ qua dòng NGC se."},
            {"Cột": "", "Bắt buộc": "", "Ghi chú": "App chỉ đọc sheet đầu tiên; tối đa 5.000 dòng."},
        ]  # fmt: skip
        content = ExcelWriter().write({"Sản lượng": rows, "Hướng dẫn": guide})
        return FileDownloadDTO(filename="mau-file-san-luong.xlsx", content=content, mime_type=MimeType.XLSX)


DEPT_TITLES = {
    ReportDepartment.HCM: "NHUỘM HCM",
    ReportDepartment.TCDN: "NHUỘM DN",
    ReportDepartment.WEAVING_HCM: "DỆT HCM",
}
HEAD_FILL = PatternFill("solid", fgColor="DDEBF7")
BOLD = Font(bold=True)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
FIRST_ROW = 6  # BR-201: data from row 6 like the sample
LEFT_HEAD = ("STT", "Loại hàng", "Số PO", "Mặt hàng", "Quy trình", "Nhuộm?", "Nguyên liệu", "Cấp màu", "Khách hàng",
             "Số met")  # fmt: skip
RIGHT_HEAD = ("Chênh lệch nhận gia công (GP amount)", "GC?", "Số kg", "Nguồn đơn giá", "Trạng thái phiếu", "Ngành kiểm",
              "Chỗ lệch", "Ghi chú")  # fmt: skip
# 2026-12-22 (d) BR-216: the weaving sample (no Nhuộm? / Nguyên liệu / Cấp màu / GC?, + ĐVT and Giá nhận GC)
WEAVING_LEFT = ("STT", "Loại hàng", "Số PO", "Mặt hàng", "Quy trình", "Khách hàng", "Sản lượng", "ĐVT")
WEAVING_RIGHT = ("Chênh lệch nhận gia công (GP amount)", "Giá nhận GC", "Số kg", "Nguồn đơn giá", "Trạng thái phiếu",
                 "Ngành kiểm", "Chỗ lệch", "Ghi chú")  # fmt: skip


def _col(n: int) -> str:
    return get_column_letter(n)


class RevenueExcelBuilder(BaseBuilder[FileDownloadDTO]):
    """F-14 (BR-201): sheet "Details_T<MM>.<YY>" laid out like the department sample (2-level header, Excel formulas)
    + sheet "BCDT_SO" (BR-122 totals, VND and USD at the report rate of the year, BR-200)."""

    def __init__(self, report: RevenueReport, rate: Decimal | None = None,
                 statuses: dict[int, tuple[str, str]] | None = None) -> None:  # fmt: skip
        self.report = report
        self.rate = rate if rate is not None else report.report_rate
        self.statuses = statuses or {}

    def _details(self, book: Workbook) -> None:
        r = self.report
        sheet = book.active
        sheet.title = f"Details_T{r.month:02d}.{r.year % 100:02d}"
        sheet["A1"] = f"BÁO CÁO DOANH THU NGÀNH {DEPT_TITLES[r.department]}"
        sheet["A2"] = f"THÁNG {r.month:02d} NĂM {r.year}" + (f" – {r.label.upper()}" if r.report_type == ReportType.PLAN
                                                              else "")  # fmt: skip
        sheet["A1"].font = sheet["A2"].font = Font(bold=True, size=14)
        weaving = r.department == ReportDepartment.WEAVING_HCM
        left_head, right_head = (WEAVING_LEFT, WEAVING_RIGHT) if weaving else (LEFT_HEAD, RIGHT_HEAD)
        qty_n = left_head.index("Sản lượng" if weaving else "Số met") + 1
        unit0 = len(left_head) + 1  # K
        amount0 = unit0 + len(COST_LABELS) + 1  # T
        right0 = amount0 + len(COST_LABELS) + 1  # AC
        for n, label in enumerate(left_head, start=1):
            sheet.cell(row=4, column=n, value=label)
            sheet.merge_cells(start_row=4, start_column=n, end_row=5, end_column=n)
        sheet.cell(row=4, column=unit0, value="Chi phí sản xuất (đ/ĐVT)" if weaving else "Chi phí sản xuất (đ/m)")
        sheet.merge_cells(start_row=4, start_column=unit0, end_row=4, end_column=amount0 - 1)
        sheet.cell(row=4, column=amount0, value="Tổng doanh thu (đồng)")
        sheet.merge_cells(start_row=4, start_column=amount0, end_row=4, end_column=right0 - 1)
        for k, label in enumerate((*COST_LABELS, "Tổng cộng")):
            sheet.cell(row=5, column=unit0 + k, value=label)
            sheet.cell(row=5, column=amount0 + k, value=label)
        for k, label in enumerate(right_head):
            sheet.cell(row=4, column=right0 + k, value=label)
            sheet.merge_cells(start_row=4, start_column=right0 + k, end_row=5, end_column=right0 + k)
        for row in sheet.iter_rows(min_row=4, max_row=5, max_col=right0 + len(right_head) - 1):
            for cell in row:
                cell.font, cell.alignment, cell.fill = BOLD, CENTER, HEAD_FILL
        meters_col = _col(qty_n)
        for i, line in enumerate(r.lines):
            n = FIRST_ROW + i
            doc_status, review = self.statuses.get(line.no, ("", ""))
            if weaving:
                left: tuple[object, ...] = (line.no, line.kind, line.oc_no, line.item_code, line.process, line.customer,
                                            float(line.meters), line.unit_name)  # fmt: skip
            else:
                left = (line.no, line.kind, line.oc_no, line.item_code, line.process, line.dyed, line.material,
                        line.color_level, line.customer, float(line.meters))  # fmt: skip
            for k, value in enumerate(left, start=1):
                sheet.cell(row=n, column=k, value=value)
            for k, field in enumerate(COST_FIELDS):
                sheet.cell(row=n, column=unit0 + k, value=round(float(getattr(line.unit, field)), 2))
                sheet.cell(row=n, column=amount0 + k, value=f"=${meters_col}{n}*{_col(unit0 + k)}{n}")
            last = len(COST_FIELDS)
            sheet.cell(row=n, column=unit0 + last, value=f"=SUM({_col(unit0)}{n}:{_col(unit0 + last - 1)}{n})")
            sheet.cell(row=n, column=amount0 + last, value=f"=SUM({_col(amount0)}{n}:{_col(amount0 + last - 1)}{n})")
            kg = float(line.kg) if line.kg is not None else None
            if weaving:  # BR-216: GP = (Giá nhận GC - Tổng) x Sản lượng, like the sample
                price = float(line.job_price) if line.is_job and line.job_price else None
                gp: object = (f"=({_col(right0 + 1)}{n}-{_col(unit0 + last)}{n})*{meters_col}{n}" if price is not None
                              else 0)  # fmt: skip
                right: tuple[object, ...] = (gp, price, kg, line.source, doc_status, review, "; ".join(line.gaps),
                                             line.note)  # fmt: skip
            else:
                right = (round(float(line.gp), 0), line.outsource_scope, kg, line.source, doc_status, review,
                         "; ".join(line.gaps), line.note)  # fmt: skip
            for k, value in enumerate(right):
                sheet.cell(row=n, column=right0 + k, value=value)
        sheet.freeze_panes = sheet.cell(row=FIRST_ROW, column=unit0)
        for n, width in ((3, 26), (4, 18), (5, 30), (9, 28)):
            sheet.column_dimensions[_col(n)].width = width

    def _summary(self, book: Workbook) -> None:
        r, t = self.report, self.report.totals
        rate = float(self.rate) if self.rate else None
        full, stage = _outsourcing_split(t, r.lines)
        sheet = book.create_sheet("BCDT_SO")
        sheet["A1"] = f"BÁO CÁO DOANH THU - THÁNG {r.month:02d} NĂM {r.year}" + (
            f" ({r.label})" if r.report_type == ReportType.PLAN else "")  # fmt: skip
        sheet["A1"].font = Font(bold=True, size=13)
        for k, label in enumerate(("Khoản mục", "VND", "USD", "ĐVT"), start=1):
            cell = sheet.cell(row=3, column=k, value=label)
            cell.font, cell.fill = BOLD, HEAD_FILL
        weaving = r.department == ReportDepartment.WEAVING_HCM
        volume: list[tuple[str, Decimal, str]] = (
            [("Sản lượng dệt", t.meters, "met"), ("Sản lượng GC công đoạn", t.kg_volume, "kg")] if weaving
            else [("Sản lượng", t.meters, "met")])  # fmt: skip  # BR-214
        rows: list[tuple[str, Decimal, str]] = [
            *volume, ("Doanh thu hàng công ty", t.company_revenue, "VND"),
            ("Doanh thu hàng nhận gia công", t.job_revenue, "VND"),
            ("Chênh lệch DT nhận gia công", t.job_gp, "VND"), ("Tổng doanh thu", t.grand_total, "VND"),
        ]  # fmt: skip
        rows += [(label, getattr(t.items, f), "VND") for label, f in zip(COST_LABELS[:-1], COST_FIELDS[:-1],
                                                                          strict=True)]  # fmt: skip
        if weaving:  # BR-216: one "GC ngoài" line (no GC? column on the weaving report)
            rows += [("GC ngoài", t.items.outsourcing, "VND")]
        else:
            rows += [("GC ngoài _ toàn quy trình", full, "VND"), ("GC ngoài _ công đoạn", stage, "VND")]
        for i, (label, value, unit) in enumerate(rows, start=4):
            meters = unit in ("met", "kg")
            sheet.cell(row=i, column=1, value=label).font = BOLD if label == "Tổng doanh thu" else Font()
            sheet.cell(row=i, column=2, value=round(float(value), 2) if meters else round(float(value)))
            sheet.cell(row=i, column=3, value=None if meters or not rate else round(float(value) / rate, 2))
            sheet.cell(row=i, column=4, value=unit)
        note = f"{float(self.rate):,.0f}".replace(",", ".") if self.rate else "chưa có"
        sheet.cell(row=len(rows) + 5, column=1, value=f"Tỷ giá báo cáo ngành năm {r.year}: {note}")
        sheet.column_dimensions["A"].width = 34
        sheet.column_dimensions["B"].width = 20
        sheet.column_dimensions["C"].width = 16

    def build(self) -> FileDownloadDTO:
        r = self.report
        book = Workbook()
        self._details(book)
        self._summary(book)
        output = BytesIO()
        book.save(output)
        plan = f"-KH{r.plan_no}" if r.report_type == ReportType.PLAN else ""
        name = f"BCDT-{r.department.value.replace(' ', '-')}-T{r.month:02d}-{r.year}{plan}.xlsx"
        return FileDownloadDTO(filename=name, content=output.getvalue(), mime_type=MimeType.XLSX)


# ---- 2026-12-21 BR-204 / F-22 ---------------------------------------------------------------------------------------
def _num(value: Decimal | None, digits: int = 0) -> float | None:
    return round(float(value), digits) if value is not None else None


class RevenueCompareBuilder(BaseBuilder[RevenueCompareResponse]):
    def __init__(self, department: ReportDepartment, month: int, year: int, labels: Sequence[str], a: str, b: str,
                 totals: Sequence[CompareTotalRow], rows: Sequence[CompareOcRow]) -> None:  # fmt: skip
        self.department, self.month, self.year, self.labels = department, month, year, labels
        self.a, self.b, self.totals, self.rows = a, b, totals, rows

    def build(self) -> RevenueCompareResponse:
        return RevenueCompareResponse(
            department=self.department, month=self.month, year=self.year, labels=list(self.labels), a=self.a, b=self.b,
            totals=[CompareTotalDTO(**t.model_dump()) for t in self.totals],
            rows=[CompareOcDTO(**r.model_dump(exclude={"notes"}), note="; ".join(r.notes)) for r in self.rows],
        )  # fmt: skip


class RevenueCompareExcelBuilder(BaseBuilder[FileDownloadDTO]):
    """F-22: sheets "Tong hop" and "Chi tiet OC"."""

    def __init__(self, result: RevenueCompareResponse) -> None:
        self.result = result

    def build(self) -> FileDownloadDTO:
        c = self.result
        a, b = c.a, c.b
        totals = [{"Khoản mục": t.label, f"Bản A ({a})": _num(t.a), f"Bản B ({b})": _num(t.b),
                   "Chênh lệch (B - A)": _num(t.diff), "%": _num(t.pct, 2)} for t in c.totals]  # fmt: skip
        rows = [
            {"Số OC": r.oc_no, "Mặt hàng": r.item_code, "Sản lượng A": _num(r.meters_a, 2),
             "Sản lượng B": _num(r.meters_b, 2), "Lệch sản lượng %": _num(r.meters_pct, 2),
             "Tổng đ/m A": _num(r.unit_a, 2), "Tổng đ/m B": _num(r.unit_b, 2), "Doanh thu A": _num(r.revenue_a),
             "Doanh thu B": _num(r.revenue_b), "Chênh lệch": _num(r.diff), "%": _num(r.pct, 2), "Ghi chú": r.note}
            for r in c.rows
        ]  # fmt: skip
        empty = {"Số OC": None, "Mặt hàng": None, "Ghi chú": None}
        content = ExcelWriter().write({"Tong hop": totals, "Chi tiet OC": rows or [empty]})
        department = (c.department.value if c.department else "").replace(" ", "-")
        name = f"SoSanh-BCDT-{department}-T{c.month:02d}-{c.year}.xlsx"
        return FileDownloadDTO(filename=name, content=content, mime_type=MimeType.XLSX)
