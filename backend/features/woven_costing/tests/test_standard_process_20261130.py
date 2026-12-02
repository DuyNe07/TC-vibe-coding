"""Extension 2026-11-30: standard dyeing chain shown on the tab "Nhuộm" / "Chi tiết dòng" - UC-51, BR-105
(AC-107..AC-109)."""

from backend.features.woven_costing.business.norm_lookup_business import NormLookupBusiness
from backend.features.woven_costing.constants import YARN_DYED_STANDARD_PROCESS
from backend.features.woven_costing.dto.costsheet_dto import GetCostsheetRequest
from backend.features.woven_costing.dto.list_dto import StandardProcessRequest
from backend.features.woven_costing.models.norm_set import TcdnProcess, initial_tables
from backend.features.woven_costing.repositories.norm_repository import NormSetRepository
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_standard_processes_service import GetStandardProcessesService
from backend.features.woven_costing.tests.helpers import SALES_FS1, TODAY, as_user, seed_master
from backend.features.woven_costing.tests.test_bulk_approve_20261127 import _submitted

POLY = "Chuẩn Bị-CPB-Ageing room 1-Suse 1-Dyeing-Xếp Vải-Dry-Kiểm Hàng-Đóng Gói"


def test_ac107_chain_by_material_one_line_for_every_color() -> None:
    """AC-107 (BR-105): Poly, Cotton/Poly; the chain depends on the material only (Blended = one line)."""
    processes = NormLookupBusiness(initial_tables()).tcdn_standard_processes()
    assert processes["Poly"] == POLY
    assert processes["Nylon"] == POLY
    assert "Kuster-Ageing room 3-Suse 3" in processes["Cotton/Poly"]
    assert processes["Khăn"].startswith("Chuẩn Bị-Nhuộm Khăn")
    assert all(isinstance(chain, str) for chain in processes.values())  # one text per material, not per color


def test_ac108_yarn_dyed_default_and_norm_text_wins() -> None:
    """AC-108 (BR-105): empty Yarn dyed cell -> the confirmed chain; a text in the norm set is used as is."""
    tables = initial_tables()
    assert NormLookupBusiness(tables).tcdn_standard_processes()["Yarn dyed"] == YARN_DYED_STANDARD_PROCESS
    own = "Chuẩn Bị-Dyeing-Đóng Gói"
    filled = tables.model_copy(update={"tcdn_processes": [
        p.model_copy(update={"process": own}) if p.code.startswith("Nhuộm tiêu chuẩn-Yarn dyed") else p
        for p in tables.tcdn_processes
    ]})  # fmt: skip
    assert NormLookupBusiness(filled).tcdn_standard_processes()["Yarn dyed"] == own
    empty = tables.model_copy(update={"tcdn_processes": [TcdnProcess(code="Nhuộm tiêu chuẩn-Poly-White")]})
    assert "Poly" not in NormLookupBusiness(empty).tcdn_standard_processes()  # no text -> "—" on the screen


def test_ac108_service_reads_the_norm_set_of_the_sheet() -> None:
    """AC-108 (UC-51): by the code of the costsheet / job norm set; unknown or empty code -> the set in force."""
    current = NormSetRepository().effective_on(TODAY)
    assert current is not None
    service = GetStandardProcessesService(today=TODAY)
    by_code = service.handle(StandardProcessRequest(norm_set_code=current.norm_set_code))
    assert by_code.processes["Poly"] == POLY
    assert service.handle(StandardProcessRequest()).processes == by_code.processes
    assert service.handle(StandardProcessRequest(norm_set_code="DM-KHONG-CO")).processes == by_code.processes


def test_ac109_reading_the_chain_changes_no_costsheet() -> None:
    """AC-109 (hồi quy): the chain is display only - the stored costsheet and its numbers stay the same."""
    seed_master()
    sheet = _submitted()
    with as_user(SALES_FS1):
        before = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
        GetStandardProcessesService(today=TODAY).handle(StandardProcessRequest(norm_set_code=before.norm_set_code))
        after = GetCostsheetService().handle(GetCostsheetRequest(costsheet_id=sheet.id))
    assert after.result == before.result and after.input == before.input and after.status == before.status
