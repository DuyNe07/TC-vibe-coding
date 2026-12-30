"""Extension 2026-12-02 "duyệt giá ngành": BR-110 who checks what, BR-111 department status, BR-112 gaps, BR-113 reject,
BR-114 OC matching, BR-115 requests to sales, BR-116 OC file, BR-117 bulk approval, BR-118 suggested sales."""

import hashlib
import re
from collections import Counter
from collections.abc import Iterable, Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from backend.core.base import BaseBusiness, BaseBusinessRule
from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.business.process_ref_business import WR_STAGE, ProcessRefBusiness, stage_key
from backend.features.woven_costing.constants import BLENDED, HCM_COLORS, TCDN_COLORS, TCDN_STANDARD_PREFIX
from backend.features.woven_costing.models.checks import Check
from backend.features.woven_costing.models.costsheet import Costsheet
from backend.features.woven_costing.models.costsheet_input import HcmDyeingInput, TcdnDyeingInput
from backend.features.woven_costing.models.department_review import (
    DepartmentReview,
    OcFileContent,
    OcFileMatch,
    PlantProcess,
    ReviewItem,
    ReviewSources,
    SalesRequest,
    UnmatchedOc,
)
from backend.features.woven_costing.models.dyeing_job import DyeingJob, DyeingJobLine
from backend.features.woven_costing.models.enums import (
    CostsheetStatus,
    Department,
    DyePlant,
    RequestKind,
    RequestStatus,
    ReviewDocType,
    ReviewStatus,
    RoleCode,
    SaleForm,
    Team,
)
from backend.features.woven_costing.models.norm_set import NormSet
from backend.features.woven_costing.models.process_reference import StageKind
from backend.shared.utils import normalize_key

S = CostsheetStatus
ZERO = Decimal(0)
SO_TEAM = "SO"  # BR-118 (2026-12-02): costsheets made by the SO team are never suggested
REVIEW_STATUSES = (S.CHO_DUYET, S.DA_DUYET, S.DA_CHOT_DON)
DYED_FORMS = (SaleForm.FINISHED, SaleForm.DYED, SaleForm.DYEING_JOB)
LIVE_STATUSES = (S.NHAP, S.TRA_LAI, S.CHO_DUYET, S.DA_DUYET, S.DA_CHOT_DON)
PLANT_OF: dict[Department, DyePlant] = {Department.HCM: DyePlant.HCM, Department.TCDN: DyePlant.TCDN}
ROLE_OF: dict[Department, str] = {
    Department.HCM: RoleCode.NGANH_NHUOM_HCM.value,
    Department.TCDN: RoleCode.NGANH_NHUOM_TCDN.value,
    Department.WEAVING_HCM: RoleCode.NGANH_DET_HCM.value,
}
REQUEST_PREFIX = {Department.HCM: "HCM", Department.TCDN: "TCDN", Department.WEAVING_HCM: "DET"}
WEAVING_FORMS = (SaleForm.GREIGE, SaleForm.FINISHED, SaleForm.WEAVING_JOB)  # BR-125
WEAVING_STEPS = ("Se", "Hồ", "Cone", "Gia công")  # BR-126 a: steps compared with the plant process
SPEC_FIELDS = (
    ("greige_width_cm", "Khổ mộc"),
    ("greige_warp_density", "Mật độ dọc mộc"),
    ("greige_weft_density", "Mật độ ngang mộc"),
    ("greige_g_per_m", "g/m mộc"),
)
NO_DATA = "Không có dữ liệu để so, ngành tự kiểm theo số Sales nhập."
NO_OC = "Phiếu chưa có Số OC: ngành có thể yêu cầu Sales nhập OC."
MAX_OC_ROWS = 2000
MIN_REASON = 5
COLOR_SAME = {"middle": "medium"}  # BR-112 b: TCDN plant wording


WIDTHS = {1: "Khổ đơn", 2: "Khổ đôi", 3: "Khổ ba"}


def _money(value: Decimal | None) -> str:
    return f"{value or 0:,.0f}".replace(",", ".")


def _pct(value: Decimal | None) -> str:
    """A rate stored as a fraction: 0.024 -> "2,4%"."""
    text = f"{(value or 0) * 100:.2f}".rstrip("0").rstrip(".")
    return f"{text.replace('.', ',')}%"


def _number(value: Decimal | None) -> str:
    """1234.5 -> "1.234,5" (Vietnamese way), None -> "—"."""
    if value is None:
        return "—"
    text = f"{value:,.2f}".rstrip("0").rstrip(".")
    return text.replace(",", "_").replace(".", ",").replace("_", ".")


def _blend(color: str, ratios: Sequence[Decimal], labels: Sequence[str]) -> str:
    if color != BLENDED:
        return ""
    return ", ".join(f"{label} {_pct(r)}" for label, r in zip(labels, ratios, strict=False) if r)


def oc_key(value: str) -> str:
    return "".join((value or "").upper().split())


def text_key(value: str) -> str:
    key = normalize_key(value)
    return COLOR_SAME.get(key, key)


class DepartmentRoleRule(BaseBusinessRule[Check]):
    code = "BR-110"
    message = "Bạn không có quyền kiểm phiếu của ngành này."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Bạn không có quyền kiểm phiếu của ngành {target.text}."


class RejectReasonRule(BaseBusinessRule[Check]):
    code = "BR-113"
    message = "Vui lòng nhập lý do từ chối (ít nhất 5 ký tự)."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok


class RequestRule(BaseBusinessRule[Check]):
    """BR-115: one open request per OC and department; a sales person and the OC / costsheet are required."""

    code = "BR-115"
    message = "Yêu cầu chưa đủ thông tin."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class OcFileRule(BaseBusinessRule[Check]):
    code = "BR-116"
    message = "File OC không có cột OC."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return target.text or self.message


class BulkReasonRule(BaseBusinessRule[Check]):
    code = "BR-117"
    message = "Vui lòng nhập lý do từ chối."

    def is_satisfied_by(self, target: Check) -> bool:
        return target.ok

    def describe_violation(self, target: Check) -> str:
        return f"Dòng {target.text}: vui lòng nhập lý do từ chối."


class DepartmentReviewBusiness(BaseBusiness[ReviewItem]):
    # ---- BR-110 ----------------------------------------------------------------------------------------------------
    def departments(self, roles: frozenset[str]) -> list[Department]:
        """The departments a user checks: his department roles; SO (or no user) both."""
        if RoleCode.SO.value in roles:
            return list(Department)
        return [d for d in Department if ROLE_OF[d] in roles]

    def ensure_department(self, roles: frozenset[str], department: Department) -> None:
        DepartmentRoleRule().check(Check(ok=department in self.departments(roles), text=department.value))

    @staticmethod
    def department_of(plant: DyePlant) -> Department:
        return Department.HCM if plant == DyePlant.HCM else Department.TCDN

    def sheet_in_scope(self, sheet: Costsheet, department: Department) -> bool:
        if sheet.status not in REVIEW_STATUSES:
            return False
        if department == Department.WEAVING_HCM:  # BR-125: the weaving part, every dyeing plant
            return sheet.sale_form in WEAVING_FORMS and not self.weaving_team(sheet)
        return sheet.dye_plant == PLANT_OF[department] and sheet.sale_form in DYED_FORMS

    @staticmethod
    def weaving_team(sheet: Costsheet) -> bool:
        """BR-189 (2026-12-14): a costsheet of the team Dệt is approved by its team leader, the weaving department does
        not check it again (its dyeing part still goes to the dyeing department)."""
        return sheet.team == Team.DET.value

    def weaving_not_needed(self, sheet: Costsheet) -> bool:
        """BR-189: Screen 2 shows "Dệt HCM – Không cần (team Dệt)" where the weaving check would otherwise be."""
        return self.weaving_team(sheet) and sheet.status in REVIEW_STATUSES and sheet.sale_form in WEAVING_FORMS

    def job_in_scope(self, job: DyeingJob, department: Department) -> bool:
        if department == Department.WEAVING_HCM:
            return False
        return job.dye_plant == PLANT_OF[department] and job.status in REVIEW_STATUSES

    # ---- norms of the documents ---------------------------------------------------------------------------------------
    @staticmethod
    def norm_info(norm_sets: Iterable[NormSet]) -> tuple[dict[str, dict[str, str]], dict[str, list[str]]]:
        standard: dict[str, dict[str, str]] = {}
        options: dict[str, list[str]] = {}
        for norm_set in norm_sets:
            standard[norm_set.norm_set_code] = NormLookupBusiness(norm_set.tables).tcdn_standard_processes()
            options[norm_set.norm_set_code] = [
                p.code for p in norm_set.tables.tcdn_processes if not p.code.startswith(TCDN_STANDARD_PREFIX)
            ]
        return standard, options

    def prepare(self, sources: ReviewSources, norm_sets: Iterable[NormSet]) -> ReviewSources:
        standard, options = self.norm_info(norm_sets)
        return sources.model_copy(update={"standard": standard, "stage_options": options})

    @staticmethod
    def filter_items(
        items: Sequence[ReviewItem],
        status: ReviewStatus | None = None,
        keyword: str = "",
        customer: str = "",
        sales: str = "",
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[ReviewItem]:
        """UC-56 filters (the dates are those of the last "Gửi duyệt")."""
        word = "".join((keyword or "").upper().split())
        result = []
        for i in items:
            day = i.submitted_at.date() if i.submitted_at else None
            texts = (i.doc_no, i.item_code, i.oc_no)
            if status is not None and i.status != status:
                continue
            if word and not any(word in "".join(t.upper().split()) for t in texts):
                continue
            if customer and normalize_key(customer) != normalize_key(i.customer_name):
                continue
            if sales and sales != i.sales_username:
                continue
            if (date_from and (day is None or day < date_from)) or (date_to and (day is None or day > date_to)):
                continue
            result.append(i)
        return result

    # ---- UC-56 the list -------------------------------------------------------------------------------------------------
    def items(self, sources: ReviewSources, department: Department) -> list[ReviewItem]:
        result: list[ReviewItem] = []
        for sheet in sources.sheets:
            if self.sheet_in_scope(sheet, department):
                result.append(self._finish(self._sheet_item(sheet, department, sources), sources))
        for job in sources.jobs:
            if not self.job_in_scope(job, department):
                continue
            for index, line in enumerate(job.lines, start=1):
                result.append(self._finish(self._line_item(job, index, line, department), sources))
        return sorted(result, key=lambda i: i.submitted_at.timestamp() if i.submitted_at else 0.0, reverse=True)

    def _sheet_item(self, sheet: Costsheet, department: Department, sources: ReviewSources) -> ReviewItem:
        if department == Department.WEAVING_HCM:
            return self._weaving_item(sheet, sources)
        tcdn = department == Department.TCDN
        dyeing = sheet.tcdn_dyeing if tcdn else sheet.hcm_dyeing
        fields = self._dyeing_fields(sheet.tcdn_dyeing if tcdn else sheet.hcm_dyeing, job=False)
        standard = sources.standard.get(sheet.norm_set_code, {}).get(dyeing.dye_material, "") if tcdn else ""
        calculated = sheet.result.calculated
        return ReviewItem(
            department=department, doc_type=ReviewDocType.COSTSHEET, doc_id=sheet.id, doc_no=sheet.costsheet_no,
            version=sheet.version, oc_no=sheet.oc_no, doc_status=sheet.status, sales_username=sheet.sales_username,
            sales_name=sheet.sales_name, customer_name=sheet.customer_name, item_code=sheet.tcfno,
            dye_material=dyeing.dye_material, color_level=dyeing.color_level, standard_process=standard,
            dye_cost_per_m=sheet.result.dyeing_per_m if calculated else None,
            dye_loss_rate=sheet.result.dye_loss_rate if calculated else None, order_meters=sheet.order_meters,
            submitted_at=sources.submitted.get(f"{sheet.costsheet_no}#{sheet.version}"),
            fingerprint=self.fingerprint(sheet.oc_no, dyeing.dye_material, dyeing.color_level, fields["stage_keys"],
                                         fields["feature_keys"], fields["outsourcing_keys"]),
            **fields,
        )  # fmt: skip

    def _weaving_item(self, sheet: Costsheet, sources: ReviewSources) -> ReviewItem:
        """BR-126: what the weaving department sees of a costsheet."""
        specs, info = sheet.fabric_snapshot.specs, []
        bits = [f"{label} {_number(getattr(specs, field))}" for field, label in SPEC_FIELDS if getattr(specs, field)]
        info.append("Mã vải: " + (", ".join(bits) or "—") + f", độ co mắc {_pct(specs.warping_loss_rate)}")
        if sheet.fabric_overridden:
            info.append("⚠️ Sales đã sửa thông số vải trên phiếu")
        for y in sheet.yarn_lines:
            ticks = ", ".join(t for t, on in (("Se", y.is_twisted), ("Hồ", y.is_sized)) if on)
            side = "dọc" if y.direction.value == "WARP" else "ngang"
            info.append(f"Sợi {side} {y.seq}: {y.yarn_name} ({_pct(y.ratio)})"
                        + (f" · {ticks}" if ticks else ""))  # fmt: skip
        for t in (t for t in sheet.twist_lines if t.count or t.quantity_kg):
            fiber = t.fiber_system.value if t.fiber_system else ""
            info.append(f"Se {t.direction}: {fiber} {t.count}, độ săn {t.twist or '—'}, {_number(t.quantity_kg)} kg")
        w = sheet.weaving
        if w.size_material:
            info.append(f"Hồ: {w.size_material}")
        if w.warping_band:
            info.append(f"Mắc phân băng: {w.warping_band}")
        cones = [c for c in sheet.cone_rows if c.count or c.quantity_kg]
        if cones:
            info.append("Cone: " + ", ".join(f"{c.count} ({_number(c.quantity_kg)} kg)" for c in cones))
        jobs = [(label, value) for label, value in (
            ("Gia công Se", w.twist_outsourcing_price), ("Gia công Hồ", w.size_outsourcing_price),
            ("Gia công Dệt", w.weaving_outsourcing_price), ("Gia công khác", w.other_outsourcing_price)) if value]  # fmt: skip
        if jobs:
            info.append("Gia công: " + ", ".join(f"{label} {_money(value)}" for label, value in jobs))
        result = sheet.result
        if result.calculated:
            info.append(f"Hệ số số lượng: {_number(result.quantity_factor)}")
        steps = self.weaving_steps(sheet)
        rows = {r.stage: r.items.total for r in result.cost_items}
        cost = rows.get("Se", ZERO) + rows.get("Dệt", ZERO) if result.calculated else None
        return ReviewItem(
            department=Department.WEAVING_HCM, doc_type=ReviewDocType.COSTSHEET, doc_id=sheet.id,
            doc_no=sheet.costsheet_no, version=sheet.version, oc_no=sheet.oc_no, doc_status=sheet.status,
            sales_username=sheet.sales_username, sales_name=sheet.sales_name, customer_name=sheet.customer_name,
            item_code=sheet.tcfno, stages=steps, stage_keys=steps, info=info, dye_cost_per_m=cost,
            order_meters=sheet.order_meters,
            submitted_at=sources.submitted.get(f"{sheet.costsheet_no}#{sheet.version}"),
            fingerprint=self.fingerprint(sheet.oc_no, sheet.tcfno, "", steps, info),
        )  # fmt: skip

    @staticmethod
    def weaving_steps(sheet: Costsheet) -> list[str]:
        """BR-126 a: the steps of the costsheet compared with the plant process."""
        w = sheet.weaving
        steps = []
        if any(t.quantity_kg for t in sheet.twist_lines) or any(y.is_twisted for y in sheet.yarn_lines):
            steps.append("Se")
        if w.size_material or any(y.is_sized for y in sheet.yarn_lines):
            steps.append("Hồ")
        if any(c.count or c.quantity_kg for c in sheet.cone_rows):
            steps.append("Cone")
        if any((w.twist_outsourcing_price, w.size_outsourcing_price, w.weaving_outsourcing_price,
                w.other_outsourcing_price)):  # fmt: skip
            steps.append("Gia công")
        return steps

    def _line_item(self, job: DyeingJob, index: int, line: DyeingJobLine, department: Department) -> ReviewItem:
        tcdn = department == Department.TCDN
        dyeing = line.tcdn_dyeing if tcdn else line.hcm_dyeing
        fields = self._dyeing_fields(line.tcdn_dyeing if tcdn else line.hcm_dyeing, job=True)
        results = job.result.lines
        cost = results[index - 1].cost_per_m if job.result.calculated and index <= len(results) else None
        return ReviewItem(
            department=department, doc_type=ReviewDocType.JOB, doc_id=job.id, doc_no=job.job_no, line_no=index,
            oc_no=line.oc_no, doc_status=job.status, sales_username=job.sales_username, sales_name=job.sales_name,
            customer_name=job.customer_name, item_code=line.item_code, dye_material=dyeing.dye_material,
            color_level=dyeing.color_level, dye_cost_per_m=cost, order_meters=line.quantity_m,
            submitted_at=job.updated_at,
            fingerprint=self.fingerprint(line.oc_no, dyeing.dye_material, dyeing.color_level, fields["stage_keys"],
                                         fields["feature_keys"], []),
            **fields,
        )  # fmt: skip

    def _dyeing_fields(self, dyeing: TcdnDyeingInput | HcmDyeingInput, job: bool) -> dict[str, Any]:
        """Every dyeing cell Sales typed, as shown to the department (2026-12-02): names with their prices."""
        if isinstance(dyeing, TcdnDyeingInput):
            stages, stage_keys = [], []
            for s in (s for s in dyeing.extra_stages if s.name):
                times = 1 + (s.repeat_count if job else 0)
                label = f"{s.name} ×{times}" if times > 1 else s.name
                stages.append(f"{label} ({_money(s.chemical_price)} đ/m)" if s.chemical_price else label)
                stage_keys += [s.name] * times
            features = [f"{f.name} ({_money(f.amount)} đ/m)" if f.amount else f.name
                        for f in dyeing.special_features if f.name]  # fmt: skip
            outsourcing = [] if job else [
                f.name + (" (" + ", ".join(x for x in (f"{_money(f.amount)} đ/m" if f.amount else "",
                                                    f"tiêu hao {_pct(f.loss_rate)}" if f.loss_rate else "") if x) + ")"
                            if f.amount or f.loss_rate else "")
                for f in dyeing.outsourcing_lines if f.name
            ]  # fmt: skip
            special = dyeing.special_dye
            if special and dyeing.special_dye_chemical_price:
                special += f" ({_money(dyeing.special_dye_chemical_price)} đ/m)"
            extra = ""
            if dyeing.extra_cost is not None and (dyeing.extra_cost.name or dyeing.extra_cost.items.total):
                bits = [dyeing.extra_cost.name or "Chi phí phát sinh", f"{_money(dyeing.extra_cost.items.total)} đ/m"]
                if dyeing.extra_cost_type:
                    bits.append(dyeing.extra_cost_type.value)
                if dyeing.extra_cost_loss_rate:
                    bits.append(f"tiêu hao {_pct(dyeing.extra_cost_loss_rate)}")
                if dyeing.extra_cost_reason:
                    bits.append(f"lý do sửa: {dyeing.extra_cost_reason}")
                extra = "; ".join(bits)
            return {
                "stages": stages, "stage_keys": stage_keys, "features": features,
                "feature_keys": [f.name for f in dyeing.special_features if f.name], "outsourcing": outsourcing,
                "outsourcing_keys": [] if job else [o.name for o in dyeing.outsourcing_lines if o.name],
                "special_dye": special, "wr_chemical": dyeing.wr_chemical,
                "blend": _blend(dyeing.color_level, dyeing.blend_ratios, TCDN_COLORS), "extra_cost": extra,
            }  # fmt: skip
        extra = ""
        if dyeing.extra_cost is not None and (dyeing.extra_cost.name or dyeing.extra_cost.items.total):
            extra = f"{dyeing.extra_cost.name or 'Chi phí phát sinh'}; {_money(dyeing.extra_cost.items.total)} đ/kg"
            if dyeing.extra_cost_reason:
                extra += f"; lý do sửa: {dyeing.extra_cost_reason}"
        outsourcing = [f"{o.name} ({_money(o.amount)} đ/kg)" if o.amount else o.name
                       for o in dyeing.outsourcing_lines if o.name]  # fmt: skip
        return {
            "stages": [s for s in dyeing.special_stages if s], "stage_keys": [s for s in dyeing.special_stages if s],
            "features": [f for f in dyeing.special_features if f],
            "feature_keys": [f for f in dyeing.special_features if f], "outsourcing": outsourcing,
            "outsourcing_keys": [o.name for o in dyeing.outsourcing_lines if o.name],
            "blend": _blend(dyeing.color_level, dyeing.blend_ratios, HCM_COLORS), "extra_cost": extra,
            "width": WIDTHS.get(dyeing.width_type, ""),
            "process_loss": _pct(dyeing.dye_loss_rate) if dyeing.dye_loss_rate is not None else "",
            "special_costs": [f"{c.name} ({_money(c.amount)} đ/kg)" if c.amount else c.name
                              for c in dyeing.special_costs if c.name],
        }  # fmt: skip

    def doc_items(self, doc: Costsheet | DyeingJob, sources: ReviewSources) -> list[ReviewItem]:
        """Screens 2 / 8: the department status of one document (no gaps), [] when it is not checked (BR-110); a
        costsheet with weaving and dyeing has one item per department (BR-125)."""
        department = self.department_of(doc.dye_plant)
        if isinstance(doc, Costsheet):
            items = [
                self._sheet_item(doc, d, sources)
                for d in (department, Department.WEAVING_HCM)  # dyeing line first (as before), then weaving
                if self.sheet_in_scope(doc, d)
            ]
        else:
            items = (
                [self._line_item(doc, n, line, department) for n, line in enumerate(doc.lines, start=1)]
                if self.job_in_scope(doc, department)
                else []
            )
        result = []
        for item in items:
            review = self.current_review(item, sources.reviews)
            status = self.status(item, review)
            update: dict[str, object] = {"status": status}
            if review is not None and status != ReviewStatus.WAITING:
                update |= {"reason": review.reason, "reviewed_by_name": review.reviewed_by_name,
                           "reviewed_at": review.created_at}  # fmt: skip
            result.append(item.model_copy(update=update))
        return result

    @staticmethod
    def doc_summary(items: Sequence[ReviewItem]) -> str:
        """One line "Nhuộm TCDN – <status>" for Screens 2 / 8 (a job order: approved when every line is)."""
        if not items:
            return ""
        head = items[0].department.value
        rejected = [i for i in items if i.status == ReviewStatus.REJECTED]
        if rejected:
            first = rejected[0]
            where = f" dòng {first.line_no}" if first.line_no else ""
            return f"{head} – Từ chối{where}: {first.reason} ({first.reviewed_by_name})"
        approved = [i for i in items if i.status == ReviewStatus.APPROVED]
        if len(approved) == len(items):
            last = max(approved, key=lambda i: i.reviewed_at.timestamp() if i.reviewed_at else 0.0)
            # fix 2026-12-07: local clock (stored in world time, was shown 7 hours early)
            when = f", {last.reviewed_at.astimezone():%d/%m/%Y %H:%M}" if last.reviewed_at else ""
            return f"{head} – Đã duyệt ({last.reviewed_by_name}{when})"
        if len(items) > 1:
            return f"{head} – Chờ kiểm ({len(approved)}/{len(items)} dòng đã duyệt)"
        return f"{head} – Chờ kiểm"

    @staticmethod
    def fingerprint(oc_no: str, material: str, color: str, *lists: Sequence[str]) -> str:
        raw = "|".join([oc_key(oc_no), material, color, *("/".join(x) for x in lists)])
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _finish(self, item: ReviewItem, sources: ReviewSources) -> ReviewItem:
        plant = self.plant_process(sources, item.department, item.oc_no)
        gaps, note = self.gaps(item, plant, sources)
        review = self.current_review(item, sources.reviews)
        status = self.status(item, review)
        update = {"plant": plant, "gaps": gaps, "note": note, "status": status}
        if review is not None and status != ReviewStatus.WAITING:
            update |= {"reason": review.reason, "reviewed_by_name": review.reviewed_by_name,
                       "reviewed_at": review.created_at}  # fmt: skip
        return item.model_copy(update=update)

    # ---- BR-111 ------------------------------------------------------------------------------------------------------
    @staticmethod
    def current_review(item: ReviewItem, reviews: Sequence[DepartmentReview]) -> DepartmentReview | None:
        own = [
            r
            for r in reviews
            if r.doc_id == item.doc_id and r.line_no == item.line_no and r.department == item.department
        ]
        return max(own, key=lambda r: r.created_at) if own else None

    @staticmethod
    def status(item: ReviewItem, review: DepartmentReview | None) -> ReviewStatus:
        if review is None:
            return ReviewStatus.WAITING
        if item.doc_type == ReviewDocType.COSTSHEET:
            if item.submitted_at and review.submitted_at and item.submitted_at > review.submitted_at:
                return ReviewStatus.WAITING  # sent again after the check
            return review.result
        if review.fingerprint and review.fingerprint != item.fingerprint:
            return ReviewStatus.WAITING  # the line changed since the check
        if review.result == ReviewStatus.REJECTED and review.doc_status == S.CHO_DUYET:
            return ReviewStatus.WAITING  # returned by the department, sent again
        return review.result

    # ---- BR-114 ------------------------------------------------------------------------------------------------------
    def plant_process(self, sources: ReviewSources, department: Department, oc_no: str) -> PlantProcess | None:
        wanted = oc_key(oc_no)
        if not wanted:
            return None
        for upload in sources.uploads:
            if upload.department != department:
                continue
            row = next((r for r in reversed(upload.rows) if oc_key(r.oc_no) == wanted), None)
            if row is not None:
                return PlantProcess(oc_no=row.oc_no, item_code=row.item_code, dye_material=row.dye_material,
                                    color_level=row.color_level, process=row.process, process_date=row.process_date,
                                    source=f"File OC {upload.file_name}")  # fmt: skip
        if department != Department.TCDN:
            return None
        rows = [r for r in sources.plant_rows if oc_key(r.oc_no) == wanted]
        if not rows:
            return None
        top = max(rows, key=lambda r: (r.process_date is not None, r.process_date))
        return PlantProcess(oc_no=top.oc_no, item_code=top.article, color_level=top.color_level, process=top.process,
                            process_date=top.process_date, source="Quy trình ngành")  # fmt: skip

    # ---- BR-112 ------------------------------------------------------------------------------------------------------
    def gaps(self, item: ReviewItem, plant: PlantProcess | None, sources: ReviewSources) -> tuple[list[str], str]:
        if item.department == Department.WEAVING_HCM:
            return self._weaving_gaps(item, plant, sources)
        if not item.oc_no.strip():
            return [], NO_OC
        if plant is None or not plant.has_data:
            return [], NO_DATA
        found: list[str] = []
        if plant.dye_material and text_key(plant.dye_material) != text_key(item.dye_material):
            found.append(f"Nguyên liệu: ngành {plant.dye_material}, Sales {item.dye_material or '(trống)'}")
        if plant.color_level and text_key(plant.color_level) != text_key(item.color_level):
            found.append(f"Cấp màu: ngành {plant.color_level}, Sales {item.color_level or '(trống)'}")
        if plant.process and item.department == Department.TCDN:
            found += self._stage_gaps(item, plant.process, sources)
        return found, ""

    def _weaving_gaps(
        self, item: ReviewItem, plant: PlantProcess | None, sources: ReviewSources
    ) -> tuple[list[str], str]:
        """BR-126: (b) fabric specs of the costsheet vs the fabric data today (always); (a) steps vs the plant process."""
        found: list[str] = []
        sheet = next((s for s in sources.sheets if s.id == item.doc_id), None)
        current = sources.fabrics.get(item.item_code)
        if sheet is not None:  # 2026-12-30: the data of the source the costsheet uses (BR-233)
            current = sources.fabrics.get(f"{item.item_code}|{sheet.fabric_source}", current)
        if sheet is not None and current is not None:
            for field, label in SPEC_FIELDS:
                mine, now = getattr(sheet.fabric_snapshot.specs, field), getattr(current, field)
                if mine is not None and now is not None and mine != now:
                    found.append(
                        f"Thông số vải khác dữ liệu mã vải: {label} phiếu {_number(mine)}, mã vải {_number(now)}"
                    )
        note = ""
        if not item.oc_no.strip():
            note = NO_OC
        elif plant is None or not plant.process:
            note = NO_DATA
        else:
            wanted = self.plant_weaving_steps(plant.process)
            missing = [s for s in WEAVING_STEPS if s in wanted and s not in item.stage_keys]
            extra = [s for s in WEAVING_STEPS if s in item.stage_keys and s not in wanted]
            if missing:
                found.append(f"Thiếu: {', '.join(missing)}")
            if extra:
                found.append(f"Dư: {', '.join(extra)}")
        return found, note

    @staticmethod
    def plant_weaving_steps(process: str) -> list[str]:
        """ "Se - Mắc - Cone - Dệt - Kiểm" -> ["Se", "Cone"]; Hồ, Gia công recognised without accents / case."""
        keys = [normalize_key(p) for p in re.split(r"\s*-\s*", process) if p.strip()]
        steps = []
        for step in WEAVING_STEPS:
            key = normalize_key(step)
            if any(k == key or k.startswith(key + " ") for k in keys):
                steps.append(step)
        return steps

    def _stage_gaps(self, item: ReviewItem, process: str, sources: ReviewSources) -> list[str]:
        refs = ProcessRefBusiness()
        sheet = next((s for s in sources.sheets if s.id == item.doc_id), None)
        norm_code = sheet.norm_set_code if sheet else self._job_norm(item, sources)
        standard = sources.standard.get(norm_code, {}).get(item.dye_material, "")
        expected = refs.suggest(process, standard, sources.stage_options.get(norm_code, []), [], [], [], job=False)
        want = Counter(stage_key(s.name) for s in expected.extra_stages)
        have = Counter(stage_key(s) for s in item.stage_keys)
        names = {stage_key(s.name): s.name for s in expected.extra_stages}
        names |= {stage_key(s): s for s in item.stage_keys}
        if item.wr_chemical and not have[stage_key(WR_STAGE)]:  # fix 2026-12-18: the WR feature is the WR stage
            have[stage_key(WR_STAGE)] = 1
            names[stage_key(WR_STAGE)] = WR_STAGE
        missing = [names[k] for k in want for _ in range(want[k] - have[k])]
        extra = [names[k] for k in have for _ in range(have[k] - want[k])]
        want_f = {stage_key(f.name): f.name for f in expected.special_features}
        have_f = {stage_key(f): f for f in item.feature_keys}
        missing += [v for k, v in want_f.items() if k not in have_f]
        extra += [v for k, v in have_f.items() if k not in want_f]
        if item.doc_type == ReviewDocType.COSTSHEET:
            want_o = {stage_key(o.name): o.name for o in expected.outsourcing_lines}
            have_o = {stage_key(o): o for o in item.outsourcing_keys}
            missing += [v for k, v in want_o.items() if k not in have_o]
            extra += [v for k, v in have_o.items() if k not in want_o]
        unknown = [m.source for m in refs.map_process(process) if m.kind == StageKind.UNKNOWN]
        result = []
        if missing:
            result.append(f"Thiếu: {', '.join(missing)}")
        if extra:
            result.append(f"Dư: {', '.join(extra)}")
        if unknown:
            result.append(f"Chưa ghép được: {', '.join(unknown)}")
        return result

    @staticmethod
    def _job_norm(item: ReviewItem, sources: ReviewSources) -> str:
        job = next((j for j in sources.jobs if j.id == item.doc_id), None)
        return job.norm_set_code if job else ""

    # ---- BR-113 ------------------------------------------------------------------------------------------------------
    @staticmethod
    def ensure_reason(reason: str) -> str:
        text = (reason or "").strip()
        RejectReasonRule().check(Check(ok=len(text) >= MIN_REASON))
        return text

    @staticmethod
    def return_reason(department: Department, reason: str) -> str:
        return f"Ngành {department.value} từ chối: {reason}"

    # ---- BR-115 / BR-118 ---------------------------------------------------------------------------------------------
    @staticmethod
    def ensure_request(ok: bool, message: str) -> None:
        RequestRule().check(Check(ok=ok, text=message))

    @staticmethod
    def open_request(requests: Sequence[SalesRequest], department: Department, oc_no: str) -> SalesRequest | None:
        wanted = oc_key(oc_no)
        return next(
            (
                r
                for r in requests
                if wanted and r.department == department and r.status == RequestStatus.WAITING
                and oc_key(r.oc_no) == wanted
            ),
            None,
        )  # fmt: skip

    @staticmethod
    def next_request_no(department: Department, existing: Sequence[str], year: int) -> str:
        prefix = f"YC-{REQUEST_PREFIX[department]}-{year}-"
        numbers = [int(n[len(prefix) :]) for n in existing if n.startswith(prefix) and n[len(prefix) :].isdigit()]
        return f"{prefix}{max(numbers, default=0) + 1:05d}"

    @staticmethod
    def completion(request: SalesRequest, sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob]) -> tuple[str, str]:
        """BR-115: (document id, number) that fulfils the request, ("", "") while still waiting."""
        if request.kind == RequestKind.ENTER_OC:
            done = [s for s in sheets if s.costsheet_no == request.doc_no and s.status in LIVE_STATUSES and s.oc_no]
            top = max(done, key=lambda s: s.version) if done else None
            return (top.id, top.label) if top else ("", "")
        wanted = oc_key(request.oc_no)
        for sheet in sheets:
            if sheet.status in REVIEW_STATUSES and oc_key(sheet.oc_no) == wanted:
                return sheet.id, sheet.label
        for job in jobs:
            if job.status in REVIEW_STATUSES and any(oc_key(line.oc_no) == wanted for line in job.lines):
                return job.id, job.job_no
        return "", ""

    @staticmethod
    def suggest_sales(buyer: str, sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob]) -> tuple[str, str]:
        """BR-118: the sales person who last priced for this customer ("" when none); never a team SO costsheet
        (2026-12-02)."""
        wanted = normalize_key(buyer)
        if not wanted:
            return "", ""
        docs: list[Costsheet | DyeingJob] = [d for d in (*sheets, *jobs) if d.sales_username and d.team != SO_TEAM]
        mine = [d for d in docs if normalize_key(d.customer_name) == wanted]
        if not mine:
            mine = [d for d in docs if wanted in normalize_key(d.customer_name)]
        if not mine:
            return "", ""
        top = max(mine, key=lambda d: d.created_at)
        return top.sales_username, top.sales_name

    @staticmethod
    def sales_options(sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob]) -> list[tuple[str, str]]:
        """BR-118: the sales people of the "Sales nhận" boxes (username, name), without team SO, by name."""
        found: dict[str, str] = {}
        for doc in (*sheets, *jobs):
            if doc.sales_username and doc.team != SO_TEAM:
                found[doc.sales_username] = doc.sales_name
        return sorted(found.items(), key=lambda x: x[1])

    # ---- BR-116 / BR-117 ---------------------------------------------------------------------------------------------
    @staticmethod
    def ensure_oc_file(content: OcFileContent, has_oc_column: bool) -> None:
        OcFileRule().check(Check(ok=has_oc_column, text="File OC không có cột OC."))
        OcFileRule().check(
            Check(ok=len(content.rows) <= MAX_OC_ROWS, text="File OC quá 2.000 dòng, vui lòng chia nhỏ.")
        )

    @staticmethod
    def ensure_bulk_reasons(reasons: Sequence[tuple[int, str]]) -> None:
        for row, reason in reasons:
            BulkReasonRule().check(Check(ok=len((reason or "").strip()) >= MIN_REASON, text=str(row)))

    def match_items(self, rows_oc: Sequence[str], items: Sequence[ReviewItem]) -> dict[str, list[ReviewItem]]:
        """BR-114: OC of a file row -> the items carrying it (latest version of a costsheet only)."""
        by_oc: dict[str, list[ReviewItem]] = {}
        for item in items:
            if item.oc_no:
                by_oc.setdefault(oc_key(item.oc_no), []).append(item)
        result: dict[str, list[ReviewItem]] = {}
        for oc in rows_oc:
            found = by_oc.get(oc_key(oc), [])
            sheets = [i for i in found if i.doc_type == ReviewDocType.COSTSHEET]
            latest: dict[str, ReviewItem] = {}
            for i in sheets:
                if i.doc_no not in latest or i.version > latest[i.doc_no].version:
                    latest[i.doc_no] = i
            result[oc_key(oc)] = [*latest.values(), *(i for i in found if i.doc_type == ReviewDocType.JOB)]
        return result

    def match_file(
        self,
        content: OcFileContent,
        items: Sequence[ReviewItem],
        sources: ReviewSources,
        requests: Sequence[SalesRequest],
        department: Department,
    ) -> OcFileMatch:
        """UC-61 / UC-62: each file OC -> its items (file order) or an unmatched row with reason and sales (BR-118)."""
        found = self.match_items([r.oc_no for r in content.rows], items)
        result = OcFileMatch()
        seen: set[tuple[str, int]] = set()
        for row in content.rows:
            hits = found.get(oc_key(row.oc_no), [])
            for item in hits:
                if (item.doc_id, item.line_no) not in seen:
                    seen.add((item.doc_id, item.line_no))
                    result.matched.append(item)
            if hits:
                continue
            reason, username, name = self.unmatched_reason(row.oc_no, sources.sheets, sources.jobs)
            if not username:
                username, name = self.suggest_sales(row.buyer, sources.sheets, sources.jobs)
            waiting = self.open_request(requests, department, row.oc_no)
            result.unmatched.append(UnmatchedOc(oc_no=row.oc_no, item_code=row.item_code, buyer=row.buyer,
                                                reason=reason, sales_username=username, sales_name=name,
                                                open_request=waiting.request_no if waiting else ""))  # fmt: skip
        return result

    @staticmethod
    def unmatched_reason(oc_no: str, sheets: Sequence[Costsheet], jobs: Sequence[DyeingJob]) -> tuple[str, str, str]:
        """(reason, sales username, sales name) of an OC without a document in the list (BR-114)."""
        wanted = oc_key(oc_no)
        draft = [s for s in sheets if oc_key(s.oc_no) == wanted and s.status in (S.NHAP, S.TRA_LAI)]
        if draft:
            top = max(draft, key=lambda s: s.version)
            return f"Sales {top.sales_name} chưa gửi duyệt phiếu {top.label}", top.sales_username, top.sales_name
        job = next((j for j in jobs if j.status in (S.NHAP, S.TRA_LAI)
                    and any(oc_key(line.oc_no) == wanted for line in j.lines)), None)  # fmt: skip
        if job is not None:
            return f"Sales {job.sales_name} chưa gửi duyệt phiếu {job.job_no}", job.sales_username, job.sales_name
        return "Chưa có phiếu nào mang OC này", "", ""
