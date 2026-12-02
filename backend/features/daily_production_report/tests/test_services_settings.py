"""Service tests of Screen 5 (UC-15..UC-19, UC-26)."""

from datetime import date
from decimal import Decimal

import pytest

from backend.core.base import EmptyRequest
from backend.core.exceptions import BusinessRuleViolation
from backend.features.daily_production_report.controllers.daily_production_report_controller import (
    DailyProductionReportController,
)
from backend.features.daily_production_report.dto.common_dto import ReportDateRequest
from backend.features.daily_production_report.dto.entry_dto import OpenEntryFormRequest, SubmitEntryRequest
from backend.features.daily_production_report.dto.settings_dto import (
    FixedTargetRowDTO,
    HolidayRowDTO,
    MailSettingsDTO,
    NoteTemplateRowDTO,
    SaveFixedTargetsRequest,
    SaveHolidaysRequest,
    SaveNoteTemplatesRequest,
    SaveThresholdsRequest,
)
from backend.features.daily_production_report.exceptions import ApproverRequiredError
from backend.features.daily_production_report.models.daily_report import DailyReport
from backend.features.daily_production_report.models.enums import ReportStatus
from backend.features.daily_production_report.repositories.daily_report_repository import DailyReportRepository
from backend.features.daily_production_report.services.get_settings_service import GetSettingsService
from backend.features.daily_production_report.services.open_entry_form_service import OpenEntryFormService
from backend.features.daily_production_report.services.submit_entry_service import SubmitEntryService
from backend.features.daily_production_report.tests.conftest import valid_values, vn

D = Decimal
ctrl = DailyProductionReportController()


def settings(clock):
    return GetSettingsService(clock).handle(EmptyRequest())


def test_uc26_initial_settings_without_seeding(clock) -> None:
    current = settings(clock)
    targets = {(t.unit_code, t.item_code): t for t in current.targets}
    assert targets[("KNIT_HCM", "target_inside_sale_kg")].value == 26500
    assert len(current.thresholds) == 18 and current.thresholds[0].value == 70
    assert len(current.templates) == 5 and current.templates[0].id is None
    assert current.mail.intro_template == "I would like to send you the daily report of production on {date}."


def test_ac28_fixed_target_from_a_date(clock) -> None:
    row = FixedTargetRowDTO(
        unit_code="KNIT_HCM", item_code="target_inside_sale_kg", value=D(27000), effective_from=date(2026, 12, 1)
    )
    message = ctrl.save_fixed_targets(SaveFixedTargetsRequest(rows=[row])).message
    assert message == "Đã lưu: Mục tiêu Inside - Sale order (kg) = 27.000 áp dụng từ 01/12/2026."
    with pytest.raises(BusinessRuleViolation, match="01/01/2026"):
        ctrl.save_fixed_targets(
            SaveFixedTargetsRequest(rows=[row.model_copy(update={"effective_from": date(2025, 12, 31)})])
        )
    unchanged = FixedTargetRowDTO(
        unit_code="KNIT_HCM", item_code="mc_single", value=D(103), effective_from=date(2026, 1, 1)
    )
    assert ctrl.save_fixed_targets(SaveFixedTargetsRequest(rows=[unchanged])).message == "Không có thay đổi nào."
    history = settings(lambda: vn(2026, 12, 2)).target_history
    sale = [h for h in history if h.item_code == "target_inside_sale_kg"]
    assert [(h.value, h.effective_from) for h in sale] == [(26500, date(2026, 1, 1)), (27000, date(2026, 12, 1))]
    today = {(t.unit_code, t.item_code): t.value for t in settings(lambda: vn(2026, 12, 2)).targets}
    assert today[("KNIT_HCM", "target_inside_sale_kg")] == 27000


def test_ac29_threshold_raised_then_off(clock) -> None:
    rows = settings(clock).thresholds
    raised = [r.model_copy(update={"value": D(80)}) if r.key == "BR-31" else r for r in rows]
    assert ctrl.save_thresholds(SaveThresholdsRequest(rows=raised)).message == "Đã lưu ngưỡng ghi chú."
    request = SubmitEntryRequest(unit_code="KNIT_HCM", report_date=date(2026, 11, 28), values=valid_values("KNIT_HCM"))
    with pytest.raises(BusinessRuleViolation, match="dưới 80%"):
        SubmitEntryService(clock).handle(request)
    off = [r.model_copy(update={"active": False}) if r.key == "BR-31" else r for r in raised]
    ctrl.save_thresholds(SaveThresholdsRequest(rows=off))
    SubmitEntryService(clock).handle(request)
    with pytest.raises(BusinessRuleViolation, match="0 đến 1000"):
        ctrl.save_thresholds(SaveThresholdsRequest(rows=[rows[0].model_copy(update={"value": D(2000)})]))


def test_ac30_note_templates(clock) -> None:
    rows = settings(clock).templates
    new = NoteTemplateRowDTO(text="Yarn shortage from supplier.", unit_code="SPIN_4")
    assert ctrl.save_note_templates(SaveNoteTemplatesRequest(rows=[*rows, new])).message == "Đã lưu câu ghi chú mẫu."
    stored = settings(clock).templates
    assert len(stored) == 6 and all(t.id for t in stored)
    form = OpenEntryFormService(clock).handle(OpenEntryFormRequest(unit_code="SPIN_4"))
    assert "Yarn shortage from supplier." in form.note_templates
    with pytest.raises(BusinessRuleViolation, match="tiếng Anh"):
        ctrl.save_note_templates(SaveNoteTemplatesRequest(rows=[*stored, NoteTemplateRowDTO(text="Thiếu sợi")]))
    with pytest.raises(BusinessRuleViolation, match="Câu mẫu này đã có"):
        ctrl.save_note_templates(
            SaveNoteTemplatesRequest(rows=[*stored, NoteTemplateRowDTO(text="output was low due to power cut.")])
        )
    ctrl.save_note_templates(SaveNoteTemplatesRequest(rows=stored[:2]))
    assert len(settings(clock).templates) == 2  # missing rows flagged deleted


def test_ac31_holidays(clock) -> None:
    message = ctrl.save_holidays(
        SaveHolidaysRequest(rows=[HolidayRowDTO(holiday_date=date(2026, 11, 24), name="Company holiday")])
    )
    assert message.message == "Đã thêm ngày lễ 24/11/2026."
    status = ctrl.get_submission_status(ReportDateRequest(report_date=date(2026, 11, 23)))
    assert status.deadline == vn(2026, 11, 25, 10)
    with pytest.raises(BusinessRuleViolation, match="Chủ nhật"):
        ctrl.save_holidays(SaveHolidaysRequest(rows=[HolidayRowDTO(holiday_date=date(2026, 11, 29), name="x")]))
    DailyReportRepository().save(DailyReport(report_date=date(2026, 11, 20), status=ReportStatus.APPROVED))
    with pytest.raises(BusinessRuleViolation, match="đã có báo cáo duyệt"):
        rows = [
            HolidayRowDTO(holiday_date=date(2026, 11, 24), name="Company holiday"),
            HolidayRowDTO(holiday_date=date(2026, 11, 20), name="x"),
        ]
        ctrl.save_holidays(SaveHolidaysRequest(rows=rows))
    assert ctrl.save_holidays(SaveHolidaysRequest(rows=[])).message == "Đã xoá ngày lễ 24/11/2026."
    assert settings(clock).holidays == []


def test_ac32_mail_settings(clock) -> None:
    mail = settings(clock).mail
    with pytest.raises(BusinessRuleViolation, match="phải chứa"):
        ctrl.save_mail_settings(mail.model_copy(update={"intro_template": "Daily report."}))
    changed = MailSettingsDTO(**(mail.model_dump() | {"signature": "PI TEAM"}))
    assert ctrl.save_mail_settings(changed).message == "Đã lưu nội dung mail."
    assert settings(clock).mail.signature == "PI TEAM"


def test_settings_need_approver(as_user) -> None:
    as_user("thu.le", "SPIN_4")
    with pytest.raises(ApproverRequiredError):
        ctrl.save_holidays(SaveHolidaysRequest(rows=[]))
