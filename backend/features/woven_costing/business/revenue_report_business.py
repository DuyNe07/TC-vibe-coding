"""Extension 2026-12-02 "báo cáo doanh thu ngành": BR-119 who, BR-120 OC matching and unit costs, BR-121 kind of goods,
BR-122 amounts and totals, BR-123 USD, BR-124 locked month. Extension 2026-12-21 (Nhuộm TCDN): BR-195 price source,
BR-196 job goods, BR-197 statuses, BR-198 gaps, BR-199 "Nhuộm?" / "GC?", BR-202 slips without OC, BR-203 plan
versions, BR-204 comparison. Extension 2026-12-22 (d) (Dệt HCM): BR-212 kind of goods, BR-213 NGC se rows, BR-214 unit
and volumes, BR-215 gaps and short process."""

from collections.abc import Sequence
from decimal import Decimal

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.department_review import (
    DepartmentReview,
    PlantProcess,
    ReviewItem,
    ReviewSources,
    SalesRequest,
)
from backend.features.woven_costing.models.dyeing_job import DyeingJob, DyeingJobLine
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    ReportDepartment,
    ReportStatus,
    ReportType,
    ReviewDocType,
    RoleCode,
    SaleForm,
)
from backend.features.woven_costing.models.revenue_report import (
    MISSING,
    CompareOcRow,
    CompareTotalRow,
    RevenueLine,
    RevenueReport,
    RevenueTotals,
    RevenueView,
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
# ---- 2026-12-21 -------------------------------------------------------------------------------------------------------
HT_KIND = "HT"
HT_NO_PRICE = "Hàng HT: nhập đơn giá trong file sản lượng"  # BR-195 (a)
FILE_PRICE_UNUSED = "Đơn giá trong file không dùng (chỉ dùng cho hàng HT)"  # BR-195 (b)
DYE_STAGES = ("high pressure dyeing", "kuster", "rapid")  # BR-199
NOT_REVIEWED = "Không kiểm"  # BR-197
DYED, OUTSIDE, NOT_DYED = "X", "GC NGOÀI", "0"  # BR-199 "Nhuộm?"
FULL, STAGE = "full", "công đoạn"  # BR-199 "GC?"
UNIT_CHANGE = Decimal("0.5")  # BR-204: đ/m difference that counts as "Đổi đơn giá"
MAX_SUGGESTED = 3  # BR-202
OPEN_FOR_OC = (S.CHO_DUYET, S.DA_DUYET)  # BR-202: slips that may still receive an OC
# ---- 2026-12-22 (d) ----------------------------------------------------------------------------------------------------
NGC_SE = "NGC se"  # BR-213
NGC_SE_NO_PRICE = "Hàng NGC se: nhập đơn giá trong file sản lượng"
NO_JOB_PRICE = "Chưa có giá nhận GC"
KG, METERS = "kg", "mét"  # BR-214
WEAVING_COMPANY, WEAVING_JOB = "Hàng CTY", "Hàng NGC"  # BR-212 (before: "Hàng GC")
BY_SHEET = " (theo phiếu)"  # UI 4a: process written by the app


def oc_key(value: str) -> str:
    return "".join((value or "").upper().split())


def _div(a: Decimal, b: Decimal) -> Decimal:
    return a / b if b else ZERO


def is_ht(kind: str) -> bool:
    """BR-195: column "Loại hàng" = HT (case and spaces ignored)."""
    return oc_key(kind) == HT_KIND


def is_ngc_se(kind: str) -> bool:
    """BR-213: column "Loại hàng" = "NGC se" (case and spaces ignored)."""
    return oc_key(kind) == oc_key(NGC_SE)


def file_only(kind: str) -> bool:
    """BR-195 (a) / BR-213: goods priced only in the department file, never sent to Sales."""
    return is_ht(kind) or is_ngc_se(kind)


def only_outsourcing(unit: UnitCosts) -> bool:
    """BR-199: only "GC ngoài" (and CPQL) in the unit costs."""
    others = (unit.labor, unit.depreciation, unit.power, unit.material, unit.chemical, unit.fuel)
    return unit.outsourcing > 0 and not any(others)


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


class CompareRule(BaseBusinessRule[Check]):
    code = "BR-204"
    message = "Chọn 2 bản khác nhau để so sánh."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class RevenueReviewRule(BaseBusinessRule[Check]):
    code = "BR-197"
    message = "Kết quả kiểm chưa hợp lệ."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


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
            return WEAVING_JOB if is_job else WEAVING_COMPANY  # BR-212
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
        sources: ReviewSources | None = None,
    ) -> list[RevenueLine]:
        """``sources`` (2026-12-21, optional): the department review data, for the gaps of BR-198 and the stages of
        a dyeing job line in BR-199."""
        result: list[RevenueLine] = []
        items = self.review_items(sources, department) if sources is not None else {}
        weaving = department == ReportDepartment.WEAVING_HCM
        se_rows = [r for r in rows if is_ngc_se(r.kind)]  # BR-213: weaving report only, at the end (UI 2a)
        rows = [r for r in rows if not is_ngc_se(r.kind)] + (se_rows if weaving else [])
        for no, row in enumerate(rows, start=1):
            if is_ngc_se(row.kind):
                result.append(self._amounts(self.ngc_se_line(no, row)))
                continue
            oc = oc_key(row.oc_no)
            line = RevenueLine(no=no, oc_no=row.oc_no, meters=row.meters, kg=row.kg, item_code=row.item_code,
                               process=row.process, material=row.material, color_level=row.color_level,
                               customer=row.customer, kind=row.kind,
                               file_values=[row.process, row.material, row.color_level])  # fmt: skip
            sheet = self._best_sheet(sheets, department, oc)
            job_line = None if sheet is not None else self._best_job_line(jobs, department, oc)
            if sheet is not None:
                is_job = sheet.sale_form in JOB_FORMS
                dyeing = sheet.tcdn_dyeing if sheet.dye_plant == DyePlant.TCDN else sheet.hcm_dyeing
                stages = self.short_process(sheet) if weaving else ""  # BR-215
                line = line.model_copy(update={
                    "kind": self.kind(sheet.team, is_job, department), "source": f"Phiếu {sheet.label}",
                    "doc_id": sheet.id, "sales_username": sheet.sales_username, "sales_name": sheet.sales_name,
                    "is_job": is_job, "unit": self.sheet_unit(sheet, department),
                    "job_price": sheet.result.sell_price_vnd if is_job else None,
                    "item_code": row.item_code or sheet.tcfno, "customer": row.customer or sheet.customer_name,
                    "material": row.material or ("" if weaving else dyeing.dye_material),
                    "color_level": row.color_level or ("" if weaving else dyeing.color_level),
                    "process": row.process or stages, "note": self.shared_note(sheets, oc),
                    "doc_type": ReviewDocType.COSTSHEET.value,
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
                    "doc_type": ReviewDocType.JOB.value, "line_no": index + 1,
                })  # fmt: skip
            elif row.unit_costs is not None and is_ht(row.kind):  # BR-195 (a): file prices only for HT goods
                line = line.model_copy(update={"source": FILE_SOURCE, "unit": row.unit_costs, "kind": row.kind})
            elif is_ht(row.kind):
                line = line.model_copy(update={"source": MISSING, "kind": row.kind, "note": HT_NO_PRICE})
            else:
                note = self.missing_reason(row.oc_no, sheets, jobs)
                if row.unit_costs is not None and row.unit_costs.total:  # BR-195 (b)
                    note = f"{note}; {FILE_PRICE_UNUSED}"
                line = line.model_copy(update={"source": MISSING, "kind": row.kind or "Khác", "note": note})
            line = self._amounts(line)
            item = items.get((line.doc_id, line.line_no)) if line.doc_id else None
            result.append(self._flags(line, department, sheet, row, item, sources))
        return result

    # ---- 2026-12-22 (d) BR-213 / BR-215 -------------------------------------------------------------------------------
    @staticmethod
    def ngc_se_line(no: int, row: VolumeRow) -> RevenueLine:
        """BR-213: an "NGC se" row of the weaving file: kg, đ/kg and price received from the file, job goods."""
        line = RevenueLine(no=no, oc_no=row.oc_no, meters=row.meters, kg=row.kg, item_code=row.item_code,
                           process=row.process, customer=row.customer, kind=NGC_SE, unit_name=KG, is_job=True,
                           file_values=[row.process, row.material, row.color_level])  # fmt: skip
        if row.unit_costs is None or not row.unit_costs.total:
            return line.model_copy(update={"source": MISSING, "note": NGC_SE_NO_PRICE, "job_price": row.job_price})
        note = "" if row.job_price else NO_JOB_PRICE
        return line.model_copy(update={"source": FILE_SOURCE, "unit": row.unit_costs, "job_price": row.job_price,
                                       "note": note})  # fmt: skip

    @staticmethod
    def short_process(sheet: Costsheet) -> str:
        """BR-215: "Se - Mắc - Cone - Dệt - Kiểm" from the costsheet (Hồ instead of Mắc), + "(theo phiếu)" (UI 4a)."""
        steps = DepartmentReviewBusiness.weaving_steps(sheet)
        parts = ["Se"] if "Se" in steps else []
        parts.append("Hồ" if "Hồ" in steps else "Mắc")
        parts += ["Cone"] if "Cone" in steps else []
        parts += ["Dệt", "Kiểm"] + (["Gia công"] if "Gia công" in steps else [])
        return " - ".join(parts) + BY_SHEET

    @staticmethod
    def weaving_gaps(sheet: Costsheet, process: str, item: ReviewItem | None, sources: ReviewSources) -> list[str]:
        """BR-215 = BR-126: (a) steps against the process of the file (when written), (b) fabric specs always."""
        if item is None:  # e.g. a team Dệt costsheet (BR-189): same comparison, outside the review list
            steps = DepartmentReviewBusiness.weaving_steps(sheet)
            item = ReviewItem(department=Department.WEAVING_HCM, doc_type=ReviewDocType.COSTSHEET, doc_id=sheet.id,
                              doc_no=sheet.costsheet_no, version=sheet.version, oc_no=sheet.oc_no,
                              doc_status=sheet.status, item_code=sheet.tcfno, stages=steps, stage_keys=steps)  # fmt: skip
        plant = PlantProcess(oc_no=item.oc_no, item_code=item.item_code, process=process, source="File sản lượng")
        return DepartmentReviewBusiness().gaps(item, plant, sources)[0]

    # ---- 2026-12-21 BR-197 / BR-198 / BR-199 -------------------------------------------------------------------------
    @staticmethod
    def review_items(sources: ReviewSources, department: ReportDepartment) -> dict[tuple[str, int], ReviewItem]:
        """(document id, line no) -> the item of the department list (status BR-111, BR-112 data)."""
        found = DepartmentReviewBusiness().items(sources, Department(department.value))
        return {(i.doc_id, i.line_no): i for i in found}

    @staticmethod
    def dyed_flag(process: str, stages: Sequence[str], unit: UnitCosts) -> str:
        """BR-199 "Nhuộm?": X when the process (file, else the stages of the document) has a dyeing stage."""
        texts = [process] if process.strip() else list(stages)
        if any(stage in text.lower() for text in texts for stage in DYE_STAGES):
            return DYED
        return OUTSIDE if only_outsourcing(unit) else NOT_DYED

    @staticmethod
    def outsource_scope(unit: UnitCosts) -> str:
        """BR-199 "GC?": full = only GC ngoài (+CPQL); công đoạn = GC ngoài and other items; empty without GC ngoài."""
        if unit.outsourcing <= 0:
            return ""
        return FULL if only_outsourcing(unit) else STAGE

    def _flags(
        self, line: RevenueLine, department: ReportDepartment, sheet: Costsheet | None, row: VolumeRow,
        item: ReviewItem | None, sources: ReviewSources | None,
    ) -> RevenueLine:  # fmt: skip
        if department == ReportDepartment.WEAVING_HCM:  # BR-199: empty on the weaving report
            if sheet is None or line.doc_id != sheet.id or sources is None:
                return line
            return line.model_copy(update={"gaps": self.weaving_gaps(sheet, row.process, item, sources)})  # BR-215
        if sheet is not None and line.doc_id == sheet.id:
            stages = [x.name for x in sheet.result.dyeing_lines]
        else:
            stages = list(item.stage_keys) if item is not None else []
        update: dict[str, object] = {"dyed": self.dyed_flag(row.process, stages, line.unit),
                                     "outsource_scope": self.outsource_scope(line.unit)}  # fmt: skip
        if item is not None and sources is not None and (row.process or row.material or row.color_level):
            plant = PlantProcess(oc_no=row.oc_no, item_code=row.item_code, dye_material=row.material,
                                 color_level=row.color_level, process=row.process, source="File sản lượng")  # fmt: skip
            update["gaps"] = DepartmentReviewBusiness().gaps(item, plant, sources)[0]  # BR-198 = BR-112
        return line.model_copy(update=update)

    def statuses(
        self, lines: Sequence[RevenueLine], items: dict[tuple[str, int], ReviewItem], sheets: Sequence[Costsheet],
        jobs: Sequence[DyeingJob], reviews: Sequence[DepartmentReview] = (),
    ) -> dict[int, tuple[str, str]]:  # fmt: skip
        """BR-197 (always live): line no -> (status of the document, check of the department). A document no longer
        in the department list (e.g. returned to sales) shows its last check."""
        status_of = {s.id: s.status.value for s in sheets} | {j.id: j.status.value for j in jobs}
        last: dict[tuple[str, int], DepartmentReview] = {}
        for r in reviews:
            key = (r.doc_id, r.line_no)
            if key not in last or r.created_at > last[key].created_at:
                last[key] = r
        result: dict[int, tuple[str, str]] = {}
        for x in lines:
            if not x.doc_id:
                continue
            key = (x.doc_id, x.line_no)
            item, review = items.get(key), last.get(key)
            check = item.status.value if item is not None else review.result.value if review else NOT_REVIEWED
            result[x.no] = (status_of.get(x.doc_id, ""), check)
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
                      process=x.file_values[0] if x.file_values else x.process,
                      material=x.file_values[1] if x.file_values else x.material,
                      color_level=x.file_values[2] if x.file_values else x.color_level,
                      unit_costs=x.unit if x.source == FILE_SOURCE else None,
                      unit_name=x.unit_name, job_price=x.job_price if is_ngc_se(x.kind) else None)
            for x in lines
        ]  # fmt: skip

    def newly_priced(
        self, lines: Sequence[RevenueLine], department: ReportDepartment, sheets: Sequence[Costsheet],
        jobs: Sequence[DyeingJob],
    ) -> int:  # fmt: skip
        """BR-173: lines "Chưa có đơn giá" whose OC now has a costsheet / dyeing job line."""
        return sum(
            1 for x in lines
            if x.source == MISSING and not file_only(x.kind) and (self._best_sheet(sheets, department, oc_key(x.oc_no)) is not None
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
            if x.source != MISSING or file_only(x.kind):  # BR-195 (a), BR-213: HT / NGC se never go to Sales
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
        full = sum((x.amount.outsourcing for x in lines if x.outsource_scope == FULL), ZERO)  # BR-199
        meters = sum((x.meters for x in lines if x.unit_name != KG), ZERO)  # BR-214
        kg = sum((x.meters for x in lines if x.unit_name == KG), ZERO)
        return RevenueTotals(meters=meters, company_revenue=company, job_revenue=job,
                             job_gp=sum((x.gp for x in lines if x.is_job), ZERO), total_revenue=company + job,
                             items=items, outsourcing_full=full, kg_volume=kg)  # fmt: skip

    # ---- 2026-12-21 what the screen shows next to the stored lines ---------------------------------------------------
    def view(
        self, report: RevenueReport | None, sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob],
        sources: ReviewSources | None, requests: Sequence[SalesRequest],
    ) -> RevenueView:  # fmt: skip
        if report is None:
            return RevenueView(sales=DepartmentReviewBusiness.sales_options(sheets, jobs))
        department, lines = report.department, report.lines
        items = self.review_items(sources, department) if sources is not None else {}
        found = self.suggestions(lines, department, sheets)
        draft = report.status == ReportStatus.DRAFT and report.report_type == ReportType.ACTUAL
        return RevenueView(
            help=self.missing_help(lines, department, sheets, jobs, requests),
            suggestions={no: [(s.id, s.label, s.sales_username, s.sales_name) for s in docs]
                         for no, docs in found.items()},
            statuses=self.statuses(lines, items, sheets, jobs, sources.reviews if sources is not None else ()),
            sales=DepartmentReviewBusiness.sales_options(sheets, jobs),
            newly_priced=self.newly_priced(lines, department, sheets, jobs) if draft else 0,
        )  # fmt: skip

    # ---- 2026-12-21 UC-105 / BR-197: checks made on the report ---------------------------------------------------
    @staticmethod
    def review_rows(
        rows: Sequence[tuple[str, str, int, bool, bool, str]], items: dict[tuple[str, int], ReviewItem],
        department: ReportDepartment,
    ) -> list[tuple[ReviewItem, str]]:  # fmt: skip
        """Rows (OC, document id, line no, approve, reject, reason) -> (item, reject reason or "") once per document
        line; nothing is saved when one row is wrong (like BR-117)."""
        errors: list[str] = []
        chosen: list[tuple[ReviewItem, str]] = []
        seen: set[tuple[str, int]] = set()
        for oc_no, doc_id, line_no, approve, reject, reason in rows:
            if not (approve or reject):
                continue
            label = f"Dòng {oc_no.strip()}"
            item = items.get((doc_id, line_no))
            if approve and reject:
                errors.append(f"{label}: chọn Duyệt hoặc Từ chối, không chọn cả hai.")
            elif item is None:
                errors.append(f"{label}: phiếu không thuộc ngành {department.value} kiểm.")
            elif reject and len(reason.strip()) < 5:
                errors.append(f"{label}: vui lòng nhập lý do từ chối (ít nhất 5 ký tự).")
            elif (doc_id, line_no) not in seen:
                seen.add((doc_id, line_no))
                chosen.append((item, reason.strip() if reject else ""))
        RevenueReviewRule().check(Check(ok=not errors, text=" ".join(errors)))
        return chosen

    # ---- 2026-12-21 BR-202: slips without OC that may be the OC of a line --------------------------------------------
    def suggestions(
        self, lines: Sequence[RevenueLine], department: ReportDepartment, sheets: Sequence[Costsheet]
    ) -> dict[int, list[Costsheet]]:
        """Line no -> up to 3 costsheets of the department without OC (Chờ duyệt / Đã duyệt, latest version), same
        item code and (when the file has one) same customer; latest approval first."""
        latest: dict[str, Costsheet] = {}
        for sheet in sheets:
            if sheet.costsheet_no not in latest or sheet.version > latest[sheet.costsheet_no].version:
                latest[sheet.costsheet_no] = sheet
        open_ = [s for s in latest.values() if s.status in OPEN_FOR_OC and not s.oc_no.strip()
                 and self._sheet_fits(s, department)]  # fmt: skip
        result: dict[int, list[Costsheet]] = {}
        for x in lines:
            code = oc_key(x.item_code)
            if x.source != MISSING or file_only(x.kind) or not code:
                continue
            customer = oc_key(x.customer)
            found = [s for s in open_ if oc_key(s.tcfno) == code and (not customer or oc_key(s.customer_name) == customer)]
            if found:
                found.sort(key=lambda s: (s.approved_at or s.updated_at).timestamp(), reverse=True)
                result[x.no] = found[:MAX_SUGGESTED]
        return result

    @staticmethod
    def suggestion_text(found: Sequence[Costsheet]) -> str:
        return "; ".join(f"Có thể là phiếu {s.label} ({s.status.value}, chưa ghi OC)" for s in found)

    # ---- 2026-12-21 BR-203 plan versions ----------------------------------------------------------------------------
    @staticmethod
    def next_plan_no(plans: Sequence[RevenueReport]) -> int:
        return max((p.plan_no for p in plans), default=0) + 1

    @staticmethod
    def version_label(report_type: ReportType, plan_no: int) -> str:
        return f"Kế hoạch lần {plan_no}" if report_type == ReportType.PLAN else "Thực tế"

    # ---- 2026-12-21 BR-204 comparison -------------------------------------------------------------------------------
    @staticmethod
    def ensure_compare(versions: int, same: bool, month: int, year: int) -> None:
        CompareRule().check(Check(ok=versions >= 2, text=f"Tháng {month:02d}/{year} chỉ có 1 bản báo cáo, chưa có gì "
                                                         "để so sánh."))  # fmt: skip
        CompareRule().check(Check(ok=not same, text="Chọn 2 bản khác nhau để so sánh."))

    @staticmethod
    def _pct(diff: Decimal, base: Decimal) -> Decimal | None:
        return diff / base * 100 if base else None

    def compare_totals(self, a: RevenueTotals, b: RevenueTotals) -> list[CompareTotalRow]:
        pairs = [
            ("Sản lượng", a.meters, b.meters), ("Doanh thu hàng công ty", a.company_revenue, b.company_revenue),
            ("Doanh thu hàng nhận gia công", a.job_revenue, b.job_revenue),
            ("Chênh lệch DT nhận gia công", a.job_gp, b.job_gp), ("Tổng doanh thu", a.grand_total, b.grand_total),
        ]  # fmt: skip
        if a.kg_volume or b.kg_volume:  # 2026-12-22 (d) BR-214: NGC se volume of the weaving report
            pairs.insert(1, ("Sản lượng GC công đoạn (kg)", a.kg_volume, b.kg_volume))
        labels = ("Nhân công", "Khấu hao", "Điện", "Vật tư", "CPQL", "Hóa chất", "Nhiên liệu", "GC ngoài")
        fields = ("labor", "depreciation", "power", "material", "overhead", "chemical", "fuel", "outsourcing")
        pairs += [(label, getattr(a.items, f), getattr(b.items, f)) for label, f in zip(labels, fields, strict=True)]
        return [CompareTotalRow(label=label, a=x, b=y, diff=y - x, pct=self._pct(y - x, x)) for label, x, y in pairs]

    def compare_lines(self, a: Sequence[RevenueLine], b: Sequence[RevenueLine]) -> list[CompareOcRow]:
        """BR-204: one row per OC (matched like BR-114), A order first, then the OCs only in B."""

        def group(lines: Sequence[RevenueLine]) -> dict[str, list[RevenueLine]]:
            found: dict[str, list[RevenueLine]] = {}
            for x in lines:
                key = f"{NGC_SE}|{oc_key(x.item_code)}" if is_ngc_se(x.kind) else oc_key(x.oc_no)  # BR-213: no OC
                found.setdefault(key, []).append(x)
            return found

        ga, gb = group(a), group(b)
        rows: list[CompareOcRow] = []
        for key in [*ga, *(k for k in gb if k not in ga)]:
            la, lb = ga.get(key, []), gb.get(key, [])
            first = (la or lb)[0]
            meters_a, meters_b = sum((x.meters for x in la), ZERO), sum((x.meters for x in lb), ZERO)
            rev_a, rev_b = sum((x.amount.total for x in la), ZERO), sum((x.amount.total for x in lb), ZERO)
            unit_a = la[0].unit.total if la else ZERO
            unit_b = lb[0].unit.total if lb else ZERO
            notes: list[str] = []
            if not lb:
                notes.append("Chỉ có ở bản A")
            elif not la:
                notes.append("Chỉ có ở bản B")
            else:
                if abs(unit_b - unit_a) > UNIT_CHANGE:
                    notes.append("Đổi đơn giá")
                if la[0].source != lb[0].source:
                    notes.append("Đổi phiếu")
            rows.append(CompareOcRow(
                oc_no=first.oc_no, item_code=first.item_code, meters_a=meters_a, meters_b=meters_b, unit_a=unit_a,
                unit_b=unit_b, revenue_a=rev_a, revenue_b=rev_b, diff=rev_b - rev_a, pct=self._pct(rev_b - rev_a, rev_a),
                meters_pct=self._pct(meters_b - meters_a, meters_a), notes=notes,
            ))  # fmt: skip
        return rows
