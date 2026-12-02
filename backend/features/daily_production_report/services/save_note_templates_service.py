"""UC-17: save the note templates table of Screen 5 (rows missing from the table are flagged deleted)."""

from backend.core.base import BaseService
from backend.features.daily_production_report.business.access_business import AccessBusiness
from backend.features.daily_production_report.business.settings_business import SettingsBusiness
from backend.features.daily_production_report.dto.common_dto import ActionResponse
from backend.features.daily_production_report.dto.settings_dto import SaveNoteTemplatesRequest
from backend.features.daily_production_report.models.note_template import NoteTemplate
from backend.features.daily_production_report.repositories.note_template_repository import NoteTemplateRepository


class SaveNoteTemplatesService(BaseService[SaveNoteTemplatesRequest, ActionResponse]):
    def __init__(self) -> None:
        self.templates = NoteTemplateRepository()

    def execute(self, request: SaveNoteTemplatesRequest) -> ActionResponse:
        access_business = AccessBusiness()
        access_business.ensure_approver(access_business.access_from(self.current_user))
        stored = {template.id: template for template in self.templates.list_all()}
        wanted: list[NoteTemplate] = []
        for row in request.rows:
            if not row.text.strip() and not row.id:
                continue  # an empty new line of the table
            unit = access_business.unit_of(row.unit_code) if row.unit_code else None
            values = {"text": row.text.strip(), "unit_code": unit, "active": row.active}
            existing = stored.get(row.id or "")
            if existing is not None:
                wanted.append(existing.model_copy(update=values))
            else:
                wanted.append(NoteTemplate.model_construct(**values))  # checked by BR-12 / BR-64 below
        SettingsBusiness().ensure_templates(wanted)  # BR-12, BR-64
        self.templates.save_many(wanted)
        kept = {template.id for template in wanted}
        removed = [template_id for template_id in stored if template_id not in kept]
        for template_id in removed:
            self.templates.delete(template_id)
        self.logger.info("Saved %s note templates, %s removed", len(wanted), len(removed))
        return ActionResponse(message="Đã lưu câu ghi chú mẫu.")
