"""Extension 2026-12-02 "báo cáo doanh thu ngành": BR-119 who, BR-120 OC matching and unit costs, BR-121 kind of goods,
BR-122 amounts and totals, BR-123 USD, BR-124 locked month."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import SalesRequest
from backend.features.woven_costing.models.dyeing_job import DyeingJob, DyeingJobLine
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    ReportDepartment,
    ReportStatus,
    RoleCode,
    SaleForm,
)
from backend.features.woven_costing.models.revenue_report import (
    MISSING,
    RevenueLine,
    RevenueReport,
    RevenueTotals,
    UnitCosts,
    VolumeFileContent,
    VolumeRow,
)

S = CostsheetStatus
FILE_SOURCE = "File ngành"  # BR-120: đ/m written in the department file
ZERO = Decimal(0)
ONE = Decimal(1)
APPROVED = (S.DA_DUYET, S.DA_CHOT_DON)
DYED_FORMS = (SaleForm.FINISHED, SaleForm.DYED, SaleForm.DYEING_JOB)
WEAVING_FORMS = (SaleForm.GREIGE, SaleForm.FINISHED, SaleForm.WEAVING_JOB)
JOB_FORMS = (SaleForm.DYEING_JOB, SaleForm.WEAVING_JOB)
OUTSOURCING_GROUPS = ("gia công ngoài", "gia công")
ROLE_OF: dict[ReportDepartment, str] = {
    ReportDepartment.HCM: RoleCode.NGANH_NHUOM_HCM.value,
    ReportDepartment.TCDN: RoleCode.NGANH_NHUOM_TCDN.value,
    ReportDepartment.WEAVING_HCM: RoleCode.NGANH_DET_HCM.value,
}
PLANT_OF = {ReportDepartment.HCM: DyePlant.HCM, ReportDepartment.TCDN: DyePlant.TCDN}
MAX_VOLUME_ROWS = 5000


def oc_key(value: str) -> str:
    return "".join((value or "").upper().split())


def _div(a: Decimal, b: Decimal) -> Decimal:
    return a / b if b else ZERO


def _unit(items: CostItems, outsourcing: Decimal = ZERO) -> UnitCosts:
    """7 cost items (outsourcing inside "Vật tư" in the app) -> the 8 report columns."""
    return UnitCosts(labor=items.labor, depreciation=items.depreciation, power=items.power,
                     material=max(items.material - outsourcing, ZERO), overhead=items.overhead,
                     chemical=items.chemical, fuel=items.fuel, outsourcing=outsourcing)  # fmt: skip


class ReportRoleRule(BaseBusinessRule[Check]):
    code = "BR-119"
    message = "Bạn không có quyền xem báo cáo của ngành này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Bạn không có quyền xem báo cáo của ngành {target.text}."


class VolumeFileRule(BaseBusinessRule[Check]):
    code = "BR-120"
    message = "File sản lượng thiếu cột OC hoặc Sản lượng."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class LockedReportRule(BaseBusinessRule[Check]):
    code = "BR-124"
    message = "Báo cáo đã chốt, không tính lại được."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Báo cáo tháng {target.text} đã chốt, không tính lại được."


class RevenueReportBusiness(BaseBusiness[RevenueReport]):
    # ---- BR-119 ------------------------------------------------------------------------------------------------------
    def departments(self, roles: frozenset[str]) -> list[ReportDepartment]:
        if RoleCode.SO.value in roles:
            return list(ReportDepartment)
        return [d for d in ReportDepartment if ROLE_OF[d] in roles]

    def ensure_department(self, roles: frozenset[str], department: ReportDepartment) -> None:
        ReportRoleRule().check(Check(ok=department in self.departments(roles), text=department.value))

    # ---- BR-120 file / BR-124 lock ---------------------------------------------------------------------------------
    @staticmethod
    def ensure_file(content: VolumeFileContent, has_columns: bool) -> None:
        VolumeFileRule().check(Check(ok=has_columns))
        VolumeFileRule().check(Check(ok=len(content.rows) <= MAX_VOLUME_ROWS,
                                     text="File sản lượng quá 5.000 dòng, vui lòng chia nhỏ."))  # fmt: skip
        if content.errors:
            VolumeFileRule().check(Check(ok=False, text=content.errors[0]))

    @staticmethod
    def ensure_draft(report: RevenueReport | None) -> None:
        if report is not None:
            LockedReportRule().check(
                Check(ok=report.status != ReportStatus.LOCKED, text=f"{report.month:02d}/{report.year}")
            )

    @staticmethod
    def shared_note(sheets: Sequence[Costsheet], oc: str) -> str:
        """BR-171 (2026-12-09): "OC có <n> phiếu: <nos>" when the OC is on the latest version of 2+ costsheets."""
        latest: dict[str, Costsheet] = {}
        for sheet in sheets:
            if sheet.costsheet_no not in latest or sheet.version > latest[sheet.costsheet_no].version:
                latest[sheet.costsheet_no] = sheet
        numbers = sorted(
            no for no, s in latest.items() if oc_key(s.oc_no) == oc and s.status not in (S.HUY, S.DA_THAY_THE)
        )
        return f"OC có {len(numbers)} phiếu: {', '.join(numbers)}" if len(numbers) > 1 else ""

    # ---- BR-120 documents of an OC -----------------------------------------------------------------------------------
    def _sheet_fits(self, sheet: Costsheet, department: ReportDepartment) -> bool:
        if department == ReportDepartment.WEAVING_HCM:
            return sheet.sale_form in WEAVING_FORMS
        return sheet.dye_plant == PLANT_OF[department] and sheet.sale_form in DYED_FORMS

    def _best_sheet(self, sheets: Sequence[Costsheet], department: ReportDepartment, oc: str) -> Costsheet | None:
        found = [s for s in sheets if oc_key(s.oc_no) == oc and self._sheet_fits(s, department)]
        closed = [s for s in found if s.status == S.DA_CHOT_DON]  # BR-171 (2026-12-09): (1) Đã chốt đơn
        if closed:
            return max(closed, key=lambda s: (s.approved_at.timestamp() if s.approved_at else 0.0, s.version))
        approved = [s for s in found if s.status in APPROVED]
        if approved:
            return max(approved, key=lambda s: (s.approved_at.timestamp() if s.approved_at else 0.0, s.version))
        waiting = [s for s in found if s.status == S.CHO_DUYET]
        return max(waiting, key=lambda s: s.version) if waiting else None

    def _best_job_line(
        self, jobs: Sequence[DyeingJob], department: ReportDepartment, oc: str
    ) -> tuple[DyeingJob, int, DyeingJobLine] | None:
        if department == ReportDepartment.WEAVING_HCM:
            return None
        found = [
            (job, n, line)
            for job in jobs
            if job.dye_plant == PLANT_OF[department] and job.status in (*APPROVED, S.CHO_DUYET)
            for n, line in enumerate(job.lines)
            if oc_key(line.oc_no) == oc
        ]
        if not found:
            return None
        return max(found, key=lambda f: (f[0].status in APPROVED, f[0].updated_at.timestamp()))

    # ---- BR-120 unit costs ------------------------------------------------------------------------------------------
    @staticmethod
    def sheet_unit(sheet: Costsheet, department: ReportDepartment) -> UnitCosts:
        result = sheet.result
        rows = {r.stage: r.items for r in result.cost_items}
        if department == ReportDepartment.WEAVING_HCM:
            items = rows.get("Se", CostItems()).plus(rows.get("Dệt", CostItems()))
            base = result.greige_meters * (ONE - result.greige_bc_rate)
            outsourced = sum((st.amount for st in result.weaving_stages if st.stage.startswith("Gia công")), ZERO)
            unit = _unit(items)
            return unit.model_copy(update={"outsourcing": _div(outsourced, base)})
        outsourcing = ZERO
        for line in result.dyeing_lines:
            if line.group.strip().lower() in OUTSOURCING_GROUPS:
                outsourcing += line.per_m or _div(line.per_kg, result.finished_m_per_kg)
        return _unit(rows.get("Nhuộm", CostItems()), outsourcing)

    @staticmethod
    def job_unit(job: DyeingJob, index: int) -> UnitCosts:
        lines = job.result.lines
        return _unit(lines[index].items) if index < len(lines) else UnitCosts()

    # ---- BR-121 ------------------------------------------------------------------------------------------------------
    @staticmethod
    def kind(team: str, is_job: bool, department: ReportDepartment) -> str:
        if department == ReportDepartment.WEAVING_HCM:
            return "Hàng GC" if is_job else "Hàng CTY"
        team = team or "SO"
        if is_job:
            return f"{team}-GC"
        return f"{team}-FOB" if team == "FS2" else team

    # ---- UC-65 the lines -----------------------------------------------------------------------------------------------
    def lines(
        self,
        rows: Sequence[VolumeRow],
        department: ReportDepartment,
        sheets: Sequence[Costsheet],
        jobs: Sequence[DyeingJob],
    ) -> list[RevenueLine]:
        result: list[RevenueLine] = []
        for no, row in enumerate(rows, start=1):
            oc = oc_key(row.oc_no)
            line = RevenueLine(no=no, oc_no=row.oc_no, meters=row.meters, kg=row.kg, item_code=row.item_code,
                               process=row.process, material=row.material, color_level=row.color_level,
                               customer=row.customer, kind=row.kind)  # fmt: skip
            sheet = self._best_sheet(sheets, department, oc)
            job_line = None if sheet is not None else self._best_job_line(jobs, department, oc)
            if sheet is not None:
                is_job = sheet.sale_form in JOB_FORMS
                dyeing = sheet.tcdn_dyeing if sheet.dye_plant == DyePlant.TCDN else sheet.hcm_dyeing
                weaving = department == ReportDepartment.WEAVING_HCM
                stages = " - ".join(st.stage for st in sheet.result.weaving_stages if st.amount) if weaving else ""
                line = line.model_copy(update={
                    "kind": self.kind(sheet.team, is_job, department), "source": f"Phiếu {sheet.label}",
                    "doc_id": sheet.id, "sales_username": sheet.sales_username, "sales_name": sheet.sales_name,
                    "is_job": is_job, "unit": self.sheet_unit(sheet, department),
                    "job_price": sheet.result.sell_price_vnd if is_job else None,
                    "item_code": row.item_code or sheet.tcfno, "customer": row.customer or sheet.customer_name,
                    "material": row.material or ("" if weaving else dyeing.dye_material),
                    "color_level": row.color_level or ("" if weaving else dyeing.color_level),
                    "process": row.process or stages, "note": self.shared_note(sheets, oc),
                })  # fmt: skip
            elif job_line is not None:
                job, index, job_row = job_line
                dyeing = job_row.tcdn_dyeing if job.dye_plant == DyePlant.TCDN else job_row.hcm_dyeing
                line = line.model_copy(update={
                    "kind": self.kind(job.team, True, department), "source": f"Phiếu {job.job_no} dòng {index + 1}",
                    "doc_id": job.id, "sales_username": job.sales_username, "sales_name": job.sales_name,
                    "is_job": True, "unit": self.job_unit(job, index), "job_price": job_row.job_price_vnd,
                    "item_code": row.item_code or job_row.item_code, "customer": row.customer or job.customer_name,
                    "material": row.material or dyeing.dye_material, "color_level": row.color_level or dyeing.color_level,
                })  # fmt: skip
            elif row.unit_costs is not None:
                line = line.model_copy(update={"source": FILE_SOURCE, "unit": row.unit_costs,
                                               "kind": row.kind or "Khác"})  # fmt: skip
            else:
                line = line.model_copy(update={"source": MISSING, "kind": row.kind or "Khác",
                                               "note": self.missing_reason(row.oc_no, sheets, jobs)})  # fmt: skip
            result.append(self._amounts(line))
        return result

    @staticmethod
    def _amounts(line: RevenueLine) -> RevenueLine:
        """BR-122: amount = quantity x đ/m; GP of a job = quantity x (price received - cost)."""
        amount = line.unit.times(line.meters)
        gp = line.meters * (line.job_price - line.unit.total) if line.is_job and line.job_price else ZERO
        return line.model_copy(update={"amount": amount, "gp": gp})

    @staticmethod
    def missing_reason(oc_no: str, sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob]) -> str:
        wanted = oc_key(oc_no)
        mine = [s for s in sheets if oc_key(s.oc_no) == wanted]
        if mine:
            top = max(mine, key=lambda s: s.version)
            return f"Phiếu {top.label} của {top.sales_name} đang ở trạng thái {top.status.value}"
        job = next((j for j in jobs if any(oc_key(x.oc_no) == wanted for x in j.lines)), None)
        if job is not None:
            return f"Phiếu {job.job_no} của {job.sales_name} đang ở trạng thái {job.status.value}"
        return "Chưa có phiếu nào mang OC này"

    # ---- BR-172 / BR-173 (2026-12-09) ---------------------------------------------------------------------------
    @staticmethod
    def rows_of(lines: Sequence[RevenueLine]) -> list[VolumeRow]:
        """UC-101: the rows of the last saved file, rebuilt from the stored lines (đ/m of the file kept, BR-173)."""
        return [
            VolumeRow(oc_no=x.oc_no, meters=x.meters, kg=x.kg, item_code=x.item_code, kind=x.kind, customer=x.customer,
                      process=x.process, material=x.material, color_level=x.color_level,
                      unit_costs=x.unit if x.source == FILE_SOURCE else None)
            for x in lines
        ]  # fmt: skip

    def newly_priced(
        self, lines: Sequence[RevenueLine], department: ReportDepartment, sheets: Sequence[Costsheet],
        jobs: Sequence[DyeingJob],
    ) -> int:  # fmt: skip
        """BR-173: lines "Chưa có đơn giá" whose OC now has a costsheet / dyeing job line."""
        return sum(
            1 for x in lines
            if x.source == MISSING and (self._best_sheet(sheets, department, oc_key(x.oc_no)) is not None
                                        or self._best_job_line(jobs, department, oc_key(x.oc_no)) is not None)
        )  # fmt: skip

    @staticmethod
    def missing_help(
        lines: Sequence[RevenueLine], department: ReportDepartment, sheets: Sequence[Costsheet],
        jobs: Sequence[DyeingJob], requests: Sequence[SalesRequest],
    ) -> dict[int, tuple[str, str, str]]:  # fmt: skip
        """BR-172: line no -> (suggested sales username, name, waiting request number) of the lines without price.
        Sales: creator of a Nháp / Trả lại costsheet with the OC (latest version), else BR-118 by customer."""
        reviews = DepartmentReviewBusiness()
        review_department = Department(department.value)
        latest: dict[str, Costsheet] = {}
        for sheet in sheets:
            if sheet.costsheet_no not in latest or sheet.version > latest[sheet.costsheet_no].version:
                latest[sheet.costsheet_no] = sheet
        result: dict[int, tuple[str, str, str]] = {}
        for x in lines:
            if x.source != MISSING:
                continue
            oc = oc_key(x.oc_no)
            drafts = [s for s in latest.values() if oc_key(s.oc_no) == oc and s.status in (S.NHAP, S.TRA_LAI)]
            if drafts:
                top = max(drafts, key=lambda s: s.updated_at.timestamp())
                username, name = top.sales_username, top.sales_name
            else:
                username, name = reviews.suggest_sales(x.customer, sheets, jobs)
            waiting = reviews.open_request(requests, review_department, x.oc_no)
            result[x.no] = (username, name, waiting.request_no if waiting else "")
        return result

    # ---- BR-122 totals -----------------------------------------------------------------------------------------------
    @staticmethod
    def totals(lines: Sequence[RevenueLine]) -> RevenueTotals:
        items = UnitCosts()
        for line in lines:
            items = items.plus(line.amount)
        company = sum((x.amount.total for x in lines if not x.is_job), ZERO)
        job = sum((x.amount.total for x in lines if x.is_job), ZERO)
        return RevenueTotals(meters=sum((x.meters for x in lines), ZERO), company_revenue=company, job_revenue=job,
                             job_gp=sum((x.gp for x in lines if x.is_job), ZERO), total_revenue=company + job,
                             items=items)  # fmt: skip
