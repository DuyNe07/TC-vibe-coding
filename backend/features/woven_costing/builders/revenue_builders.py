"""DTOs, the F-13 sample file and the F-14 Excel report of the department revenue report (extension 2026-12-02)."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType
from backend.features.woven_costing.dto.revenue_dto import (
    RevenueLineDTO,
    RevenueMonthDTO,
    RevenueReportResponse,
    RevenueSalesDTO,
    RevenueTotalsDTO,
    UnitCostsDTO,
)
from backend.features.woven_costing.models.enums import ReportDepartment
from backend.features.woven_costing.models.revenue_report import (
    RevenueLine,
    RevenueReport,
    RevenueTotals,
    UnitCosts,
)
from backend.shared.file_io import ExcelWriter

COST_LABELS = ("Nhân công", "Khấu hao", "Điện", "Vật tư", "CPQL", "Hóa chất", "Nhiên liệu", "GC ngoài")
COST_FIELDS = ("labor", "depreciation", "power", "material", "overhead", "chemical", "fuel", "outsourcing")
DETAIL_COLUMNS = (
    "STT", "Loại hàng", "Số PO", "Mặt hàng", "Quy trình", "Nguyên liệu", "Cấp màu", "Khách hàng", "Số met", "Số kg",
    "Nguồn đơn giá", *(f"{c} (đ/m)" for c in COST_LABELS), "Tổng cộng (đ/m)", *(f"{c} (đồng)" for c in COST_LABELS),
    "Tổng doanh thu (đồng)", "Chênh lệch nhận gia công (GP amount)", "Ghi chú",
)  # fmt: skip
TITLES = {
    ReportDepartment.HCM: "NGÀNH NHUỘM HCM",
    ReportDepartment.TCDN: "NGÀNH NHUỘM DN",
    ReportDepartment.WEAVING_HCM: "NGÀNH DỆT HCM",
}


def _costs(value: UnitCosts) -> UnitCostsDTO:
    return UnitCostsDTO(**value.model_dump(), total=value.total)


def _line(line: RevenueLine) -> RevenueLineDTO:
    data = line.model_dump(exclude={"unit", "amount", "doc_id"})
    return RevenueLineDTO(**data, unit=_costs(line.unit), amount=_costs(line.amount), priced=line.priced)


def _totals(totals: RevenueTotals) -> RevenueTotalsDTO:
    return RevenueTotalsDTO(**totals.model_dump(exclude={"items"}), items=_costs(totals.items))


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
    ) -> None:
        self.report, self.department, self.departments = report, department, departments
        self.month, self.year, self.months, self.message = month, year, months, message
        self.exchange_rate = exchange_rate
        self.missing_help, self.sales_users, self.newly_priced = missing_help or {}, sales_users, newly_priced

    def _line(self, line: RevenueLine) -> RevenueLineDTO:
        dto = _line(line)
        help_ = self.missing_help.get(line.no)
        if help_ is None:
            return dto
        username, name, request_no = help_
        return dto.model_copy(update={"suggest_sales_username": username, "suggest_sales_name": name,
                                      "open_request_no": request_no})  # fmt: skip

    def build(self) -> RevenueReportResponse:
        months = [RevenueMonthDTO(month=r.month, year=r.year, status=r.status, total_revenue=r.totals.total_revenue,
                                  locked_by_name=r.locked_by_name, locked_at=r.locked_at) for r in self.months]  # fmt: skip
        base = RevenueReportResponse(department=self.department, departments=self.departments, month=self.month,
                                     year=self.year, months=months, message=self.message,
                                     exchange_rate=self.exchange_rate, newly_priced=self.newly_priced,
                                     sales_users=[RevenueSalesDTO(username=u, name=n) for u, n in self.sales_users])  # fmt: skip
        r = self.report
        if r is None:
            return base
        return base.model_copy(update={
            "exists": bool(r.file_name), "status": r.status, "file_name": r.file_name,
            "uploaded_by_name": r.uploaded_by_name, "exchange_rate": r.exchange_rate,
            "lines": [self._line(x) for x in r.lines], "totals": _totals(r.totals), "locked_by_name": r.locked_by_name,
            "locked_at": r.locked_at,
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
        ]  # fmt: skip
        guide = [
            {"Cột": "OC", "Bắt buộc": "Có", "Ghi chú": "Số OC đúng như trên costsheet / phiếu gia công. Một OC nhiều "
                                                       "dòng thì app cộng sản lượng. Xoá 2 dòng ví dụ trước khi dùng."},
            {"Cột": "Sản lượng", "Bắt buộc": "Có", "Ghi chú": "Số mét sản xuất trong tháng (số > 0)."},
            {"Cột": "Mã hàng, Số kg, Loại hàng, Khách hàng, Quy trình, Nguyên liệu, Cấp màu", "Bắt buộc": "Không",
             "Ghi chú": "Để trống thì app lấy theo phiếu Sales. Loại hàng chỉ dùng cho OC không có phiếu (ví dụ HT)."},
            {"Cột": ", ".join(COST_LABELS), "Bắt buộc": "Không",
             "Ghi chú": "Đơn giá đ/m: chỉ điền cho OC không có phiếu trong app; OC có phiếu thì app lấy theo phiếu."},
            {"Cột": "", "Bắt buộc": "", "Ghi chú": "App chỉ đọc sheet đầu tiên; tối đa 5.000 dòng."},
        ]  # fmt: skip
        content = ExcelWriter().write({"Sản lượng": rows, "Hướng dẫn": guide})
        return FileDownloadDTO(filename="mau-file-san-luong.xlsx", content=content, mime_type=MimeType.XLSX)


class RevenueExcelBuilder(BaseBuilder[FileDownloadDTO]):
    """F-14: sheet "Details_T<MM>.<YY>" (4.30a) + sheet "BCDT_SO" (BR-122, VND and USD)."""

    def __init__(self, report: RevenueReport) -> None:
        self.report = report

    def build(self) -> FileDownloadDTO:
        r = self.report
        details = []
        for line in r.lines:
            row: dict[str, object] = {
                "STT": line.no, "Loại hàng": line.kind, "Số PO": line.oc_no, "Mặt hàng": line.item_code,
                "Quy trình": line.process, "Nguyên liệu": line.material, "Cấp màu": line.color_level,
                "Khách hàng": line.customer, "Số met": float(line.meters),
                "Số kg": float(line.kg) if line.kg is not None else None, "Nguồn đơn giá": line.source,
            }  # fmt: skip
            for label, field in zip(COST_LABELS, COST_FIELDS, strict=True):
                row[f"{label} (đ/m)"] = round(float(getattr(line.unit, field)), 2)
            row["Tổng cộng (đ/m)"] = round(float(line.unit.total), 2)
            for label, field in zip(COST_LABELS, COST_FIELDS, strict=True):
                row[f"{label} (đồng)"] = round(float(getattr(line.amount, field)), 0)
            row["Tổng doanh thu (đồng)"] = round(float(line.amount.total), 0)
            row["Chênh lệch nhận gia công (GP amount)"] = round(float(line.gp), 0)
            row["Ghi chú"] = line.note
            details.append(row)
        t = r.totals
        rate = float(r.exchange_rate) if r.exchange_rate else None

        def usd(value: Decimal) -> float | None:
            return round(float(value) / rate, 2) if rate else None

        summary = [
            {"Khoản mục": f"BÁO CÁO DOANH THU {TITLES[r.department]} - THÁNG {r.month:02d} NĂM {r.year}",
             "Giá trị": None, "ĐVT": "", "USD": None},
            {"Khoản mục": "Sản lượng", "Giá trị": round(float(t.meters), 2), "ĐVT": "met", "USD": None},
            {"Khoản mục": "Doanh thu hàng công ty", "Giá trị": round(float(t.company_revenue)), "ĐVT": "VND",
             "USD": usd(t.company_revenue)},
            {"Khoản mục": "Doanh thu hàng nhận gia công", "Giá trị": round(float(t.job_revenue)), "ĐVT": "VND",
             "USD": usd(t.job_revenue)},
            {"Khoản mục": "Chênh lệch DT nhận gia công", "Giá trị": round(float(t.job_gp)), "ĐVT": "VND",
             "USD": usd(t.job_gp)},
            {"Khoản mục": "Tổng doanh thu", "Giá trị": round(float(t.total_revenue)), "ĐVT": "VND",
             "USD": usd(t.total_revenue)},
        ]  # fmt: skip
        for label, field in zip(COST_LABELS, COST_FIELDS, strict=True):
            value = getattr(t.items, field)
            summary.append({"Khoản mục": label, "Giá trị": round(float(value)), "ĐVT": "VND", "USD": usd(value)})
        summary.append({"Khoản mục": f"Tỷ giá dùng: {r.exchange_rate or 'chưa có'}", "Giá trị": None, "ĐVT": "",
                        "USD": None})  # fmt: skip
        sheet = f"Details_T{r.month:02d}.{r.year % 100:02d}"
        content = ExcelWriter().write({sheet: details or [dict.fromkeys(DETAIL_COLUMNS)], "BCDT_SO": summary})
        name = f"BCDT-{r.department.value.replace(' ', '-')}-T{r.month:02d}-{r.year}.xlsx"
        return FileDownloadDTO(filename=name, content=content, mime_type=MimeType.XLSX)
