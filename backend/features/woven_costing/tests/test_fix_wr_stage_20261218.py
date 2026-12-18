"""Fix 2026-12-18 (BR-131 g): the WR feature of the file (E91, e.g. "NON-PFC (C0)") counts as the WR stage when the
file is compared with the plant process; before, "Thiếu công đoạn WR" was shown although the file had WR."""

from backend.features.woven_costing.business.costsheet_import_business import CostsheetImportBusiness, file_stages
from backend.features.woven_costing.models.costsheet_input import TcdnDyeingInput, TcdnStageInput


def _missing(dyeing: TcdnDyeingInput, wanted: list[str]) -> list[str]:
    return [a.content for a in CostsheetImportBusiness()._stage_anomalies(file_stages(dyeing), wanted)]


def test_wr_feature_counts_as_the_wr_stage() -> None:
    dyeing = TcdnDyeingInput(dye_material="Nylon", wr_chemical="NON-PFC (C0)")
    assert _missing(dyeing, ["WR", "Cire"]) == ["Thiếu công đoạn Cire (theo quy trình ngành)"]


def test_no_wr_feature_still_reports_the_missing_wr() -> None:
    dyeing = TcdnDyeingInput(dye_material="Nylon")
    assert _missing(dyeing, ["WR"]) == ["Thiếu công đoạn WR (theo quy trình ngành)"]
    assert _missing(TcdnDyeingInput(wr_chemical="NON-PFC (C0)"), []) == [
        "Dư công đoạn WR (quy trình ngành không có)"
    ]  # fmt: skip


def test_wr_written_as_a_stage_too_is_counted_once() -> None:
    dyeing = TcdnDyeingInput(wr_chemical="NON-PFC (C0)", extra_stages=[TcdnStageInput(name="WR")])
    assert _missing(dyeing, ["WR"]) == []
