"""Phase 2 2026-12-03 "báo giá ngành Nhuộm TCDN" (UC-72..UC-89, BR-132..BR-147): AC-146..AC-161."""

from datetime import date
from decimal import Decimal

import pytest

from backend.core.exceptions import AppError
from backend.features.woven_costing.builders.norm_file_builders import NormSheetsBuilder, NormTablesBuilder
from backend.features.woven_costing.business.chemical_price_business import ChemicalPriceBusiness
from backend.features.woven_costing.business.chemical_quote_business import ChemicalQuoteBusiness
from backend.features.woven_costing.business.item_quote_business import ItemQuoteBusiness
from backend.features.woven_costing.business.quote_pick_business import QuotePickBusiness
from backend.features.woven_costing.constants import TCDN_MINUTE_SHEET
from backend.features.woven_costing.dto.costsheet_dto import (
    CostsheetActionRequest,
    QuotePickDTO,
    TcdnDyeingInputDTO,
    TcdnStageInputDTO,
)
from backend.features.woven_costing.dto.quote_dto import (
    ChemicalQuoteInputDTO,
    ChemicalQuoteListRequest,
    ChemicalQuoteRequest,
    CreateQuoteRequestRequest,
    GetQuoteRequest,
    ItemQuoteInputDTO,
    ItemQuoteRequest,
    ItemStageDTO,
    PickQuoteRequest,
    PriceFileRequest,
    QuoteFileRequest,
    QuoteLayerDTO,
    QuoteOptionsRequest,
    QuoteTarget,
    RecipeLineDTO,
    ReviewAction,
    ReviewQuotesRequest,
    SubmitQuotesRequest,
)
from backend.features.woven_costing.models.chemical_price import (
    BlendPart,
    ChemicalBlend,
    ChemicalPriceList,
    ChemicalRow,
)
from backend.features.woven_costing.models.chemical_quote import ChemicalQuote, QuoteLayer, RecipeLine
from backend.features.woven_costing.models.cost_items import CostItems
from backend.features.woven_costing.models.costsheet_input import NamedCost, QuotePick, TcdnDyeingInput, TcdnStageInput
from backend.features.woven_costing.models.enums import (
    Currency,
    DyePlant,
    QuoteKind,
    QuoteRequestStatus,
    QuoteStatus,
)
from backend.features.woven_costing.models.item_quote import ItemQuote, ItemStage
from backend.features.woven_costing.models.norm_set import initial_tables
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.quote_repository import (
    ChemicalPriceListRepository,
    QuoteRequestRepository,
)
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_quote_request_service import CreateQuoteRequestService
from backend.features.woven_costing.services.get_chemical_quote_service import GetChemicalQuoteService
from backend.features.woven_costing.services.import_quote_file_service import ImportQuoteFileService
from backend.features.woven_costing.services.list_chemical_quotes_service import ListChemicalQuotesService
from backend.features.woven_costing.services.list_quote_options_service import ListQuoteOptionsService
from backend.features.woven_costing.services.pick_quote_service import PickQuoteService
from backend.features.woven_costing.services.preview_chemical_prices_service import PreviewChemicalPricesService
from backend.features.woven_costing.services.preview_quote_file_service import PreviewQuoteFileService
from backend.features.woven_costing.services.review_quotes_service import ReviewQuotesService
from backend.features.woven_costing.services.save_chemical_prices_service import SaveChemicalPricesService
from backend.features.woven_costing.services.save_chemical_quote_service import SaveChemicalQuoteService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_item_quote_service import SaveItemQuoteService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_quotes_service import SubmitQuotesService
from backend.features.woven_costing.tests.helpers import (
    SALES_FS1,
    TODAY,
    as_user,
    create_request,
    full_input,
    seed_master,
    user,
    xlsx,
)

D = Decimal
QUOTER = user("hc1", "TCDN_BAO_GIA_HC")
PROCESS_QUOTER = user("qt1", "TCDN_BAO_GIA_QT")
PLANT_HEAD = user("tn1", "TRUONG_NGANH_TCDN")
# đ/kg of the file "[BÁO GIÁ TCDN] - BÁO GIÁ HÓA CHẤT.xlsx" (row 2 of sheet Coating x 1.000)
PRICES = {
    "L-707K": D(38000), "H2O": D("13564.82"), "E-860": D(80000), "CT-66L": D("155867.46"), "Toluene": D(59700),
    "ET-2000": D("130529.4"), "JS-177T": D(78358), "NEOSEED NR-8800": D(288000), "T-233": D("120803.68"),
    "Isol-ASF82": D(58000), "IPA": D(34000), "ACETIC ACID (CH3COOH) 98%": D(20500), "Kaya Yellow 3RL-ED": D(383910),
    "NaOH (loang 32%)": D(4610),
}  # fmt: skip


def _price_list(day: date = date(2026, 1, 1)) -> ChemicalPriceList:
    rows = [ChemicalRow(name=n, base_price=p, currency=Currency.VND, price_per_kg=p) for n, p in PRICES.items()]
    blend = ChemicalBlend(name="WP20", parts=[BlendPart(chemical="ET-2000", parts=D(200)),
                                              BlendPart(chemical="Toluene", parts=D(1074))])  # fmt: skip
    return ChemicalPriceList(price_list_code="HC-T", effective_from=day, exchange_rate=D(25930), rows=rows,
                             blends=[blend])  # fmt: skip


def _layer(glue: str, *lines: tuple[str, str]) -> QuoteLayer:
    return QuoteLayer(glue_gy=D(glue), lines=[RecipeLine(chemical=c, amount=D(a)) for c, a in lines])


CT390 = [
    _layer("100", ("L-707K", "60"), ("H2O", "40"), ("E-860", "3")),
    _layer("65", ("CT-66L", "2"), ("WP20", "10"), ("Toluene", "30"), ("JS-177T", "55")),
]


def test_ac147_coating_layers_count_every_chemical() -> None:
    """BR-133: CT-390 = 3.349,29 + 5.374,77 (JS-177T 41,52 g/m x 78,358 đ/g = 3.253,03, missed by the file)."""
    quote = ChemicalQuote(quote_code="CT-390", kind=QuoteKind.COATING, sy_item="CM60/2 X CM16 PLAIN", layers=CT390)
    result = ChemicalQuoteBusiness().calculate(quote, _price_list(), D(25930))
    assert abs(result.layers[0].total - D("3349.29")) < D("0.05")
    assert abs(result.layers[1].total - D("5374.77")) < D("0.05")
    js = next(x for x in result.layers[1].lines if x.chemical == "JS-177T")
    assert abs(js.quantity - D("41.515")) < D("0.001") and abs(js.amount - D("3253.03")) < D("0.05")
    assert abs(result.price_vnd - D("8724.07")) < D("0.05")  # type: ignore[operator]
    assert abs(result.price_usd - D("0.3364")) < D("0.0001")  # type: ignore[operator]
    assert not result.missing_chemicals


def test_ac148_bonding_width() -> None:
    quote = ChemicalQuote(quote_code="BD-001", kind=QuoteKind.BONDING, sy_item="SJ94", glue_g_m2=D(12),
                          layers=[_layer("0", ("T-233", "1"))])  # fmt: skip
    business = ChemicalQuoteBusiness()
    assert abs(business.calculate(quote, _price_list(), None).price_vnd - D("2275.54")) < D("0.01")  # type: ignore[operator]
    narrow = quote.model_copy(update={"width_inch": D(58)})
    assert abs(business.calculate(narrow, _price_list(), None).price_vnd - D("2199.68")) < D("0.01")  # type: ignore[operator]


def test_ac149_santa_without_yards_is_incomplete() -> None:
    quote = ChemicalQuote(quote_code="SA-001", kind=QuoteKind.SANTA, sy_item="YU186",
                          layers=[_layer("0", ("Isol-ASF82", "20"))])  # fmt: skip
    business = ChemicalQuoteBusiness()
    result = business.calculate(quote, _price_list(), None)
    assert result.incomplete and result.price_vnd is None
    stored = quote.model_copy(update={"result": result})
    with pytest.raises(AppError, match="Santa SA-001: chưa có số yard vải cho 100 lít."):
        business.ensure_submittable(stored)
    full = quote.model_copy(update={"yards_per_100l": D(1200)})
    assert abs(business.calculate(full, _price_list(), None).price_vnd - D("108.89")) < D("0.01")  # type: ignore[operator]
    assert not stored.model_copy(update={"status": QuoteStatus.APPROVED}).usable


def test_ac150_feature_price_and_units() -> None:
    quote = ChemicalQuote(quote_code="DB-002", kind=QuoteKind.FEATURE, sy_item="EF15690111", manual_price_vnd=D(426))
    assert ChemicalQuoteBusiness().calculate(quote, _price_list(), D(25930)).price_vnd == D(426)


def test_ac161_special_dye_recipe() -> None:
    """BR-147: % on weight in the high-pressure bath, g/l x water otherwise, + 10% loss, + CPB / Suse of the chain."""
    tables = initial_tables()
    lines = [RecipeLine(chemical="Kaya Yellow 3RL-ED", amount=D("0.255"), unit="%", bath="Nhuộm Cao áp"),
             RecipeLine(chemical="NaOH (loang 32%)", amount=D(5), unit="G/L", bath="Nhuộm Cao áp")]  # fmt: skip
    quote = ChemicalQuote(quote_code="TN-001", kind=QuoteKind.DYE, item_code="EF23700219",
                          standard_process="Nhuộm tiêu chuẩn-Poly-Dark", layers=[QuoteLayer(lines=lines)])  # fmt: skip
    result = ChemicalQuoteBusiness().calculate(quote, _price_list(), None, tables)
    assert result.layers[0].lines[0].quantity == D("0.00070125")
    assert result.layers[0].lines[1].quantity == D("0.01375")
    suse = next(x for x in result.extras if x.chemical.startswith("Suse"))
    assert suse.amount == D("7.6875")
    cpb = next(x for x in result.extras if x.chemical == "CPB Poly")
    assert cpb.amount > 0
    total = result.layers[0].total + sum(x.amount for x in result.extras)
    assert result.price_vnd == total


def test_ac146_price_rows_currency_rule() -> None:
    business = ChemicalPriceBusiness()
    raw = [
        {"no": 4, "name": "ALBATEX PS-35", "price": D(147712)},
        {"no": 5, "name": "SYNOLON BLACK AK NB", "price": D(32)},
        {"no": 6, "name": "EMPTY", "price": None},
        {"no": 7, "name": "ALBATEX PS-35", "price": D(1)},
        {"no": 8, "name": "VND CHEAP", "price": D(32), "currency": "VND"},
        {"no": 9, "name": "BAD", "price": "abc"},
    ]
    rows, warnings, errors = business.rows(raw, D(25594))
    by_name = {r.name: r for r in rows}
    assert by_name["ALBATEX PS-35"].price_per_kg == D(147712)
    assert by_name["SYNOLON BLACK AK NB"].currency == Currency.USD
    assert by_name["SYNOLON BLACK AK NB"].price_per_kg == D(819008)
    assert by_name["VND CHEAP"].price_per_kg == D(32)
    assert "Dòng 6: EMPTY chưa có đơn giá, không lưu dòng này." in warnings
    assert "Hóa chất ALBATEX PS-35 có 2 dòng, app dùng dòng 4." in warnings
    assert errors == ["Dòng 9: đơn giá của BAD phải là số."]


def test_ac146_save_price_file_and_unique_date() -> None:
    seed_master()
    head = [["Bảng giá hóa chất"], [None, None, None, 25594],
            ["Material Name", "Name Simply", "Unit in ERP", "Unit price by VND", "Unit", "Suppliers", "Month"],
            ["CHELA 200", "CHELA 200", 66720, 66720, "KG", "SAMJIN", 10], ["SYNOLON", "", 32, 819008, "KG", "", 10]]  # fmt: skip
    request = PriceFileRequest(file=xlsx([], "gia.xlsx", sheets={"Don gia HC": head}), effective_from=date(2026, 12, 1),
                               exchange_rate=D(25594))  # fmt: skip
    with as_user(user("so1", "SO")):
        preview = PreviewChemicalPricesService().handle(request)
        assert preview.row_count == 2 and preview.usd_count == 1
        SaveChemicalPricesService().handle(request)
        with pytest.raises(AppError, match="Đã có bảng đơn giá hóa chất hiệu lực từ 01/12/2026."):
            SaveChemicalPricesService().handle(request)
    stored = ChemicalPriceListRepository().list_all()[0]
    assert {r.name: r.price_per_kg for r in stored.rows}["SYNOLON"] == D(819008)
    assert stored.blends and stored.blends[0].name == "WP20"


def test_ac153_item_quote_like_the_costsheet() -> None:
    tables = initial_tables()
    business = ItemQuoteBusiness()
    quote = ItemQuote(item_quote_no="BGMH-2026-00001", quote_date=TODAY, item_code="TL1878.04.14",
                      weft_density_greige=D(106), weft_density_finished=D(128),
                      stages=[ItemStage(workshop="Nhuộm", stage="Pretreatment", minutes=D(45), output_m=D(1000)),
                              ItemStage(workshop="Phụ trợ", stage="Santa", minutes=D(60), output_m=D(1000)),
                              ItemStage(workshop="Phụ trợ", stage="Coating", minutes=D(50), output_m=D(1000),
                                        quote_code="CT-390")])  # fmt: skip
    result = business.calculate(quote, tables, "DM", _price_list(), D(25930),
                                lambda code: D("8724.07") if code == "CT-390" else None)  # fmt: skip
    assert abs(result.shrinkage - D("0.171875")) < D("0.000001")
    pretreatment, santa, coating = result.stages
    assert abs(pretreatment.items.total_without_chemical - D("175.09")) < D("0.01")
    assert pretreatment.loss_rate == 0 and pretreatment.divide_shrink
    assert not santa.divide_shrink and santa.loss_rate == D("0.01")
    assert abs(coating.items.chemical - D("8812.19")) < D("0.01")
    blank = quote.model_copy(update={"stages": [], "result": result.model_copy(update={"errors": []})})
    with pytest.raises(AppError, match="Báo giá chưa có công đoạn nào."):
        business.ensure_complete(blank)


def test_ac159_norm_file_keeps_the_minute_rates() -> None:
    tables = initial_tables()
    assert len(tables.tcdn_minute_rates) == 34
    assert tables.tcdn_minute_rates[0].rates.labor == D("2784.404396")
    book = NormSheetsBuilder(tables).build()
    assert book.sheet(TCDN_MINUTE_SHEET) is not None
    old = book.model_copy(update={"sheets": [s for s in book.sheets if s.name != TCDN_MINUTE_SHEET]})
    assert len(NormTablesBuilder(old).build().tcdn_minute_rates) == 34
    assert NormTablesBuilder(book).build().tcdn_minute_rates == tables.tcdn_minute_rates


def test_ac155_reason_needed_when_sales_changes_the_price() -> None:
    picks = QuotePickBusiness()
    pick = QuotePick(code="CT-390", price=D("8724.07"))
    same = TcdnDyeingInput(extra_stages=[TcdnStageInput(name="Coating", chemical_price=D("8724.07"), quote=pick)])
    assert picks.reason_errors(same) == []
    changed = TcdnDyeingInput(extra_stages=[TcdnStageInput(name="Coating", chemical_price=D(7000), quote=pick)])
    assert picks.reason_errors(changed) == ["Coating: Vui lòng nhập lý do sửa giá hóa chất."]
    explained = changed.model_copy(update={"extra_stages": [TcdnStageInput(
        name="Coating", chemical_price=D(7000), quote=pick.model_copy(update={"reason": "Khách chịu 1 lớp keo"}))]})  # fmt: skip
    assert picks.reason_errors(explained) == []
    assert picks.edits(explained) == ["Sửa giá hóa chất: CT-390 8.724 -> 7.000 (Khách chịu 1 lớp keo)"]
    feature = TcdnDyeingInput(special_features=[NamedCost(name="UV", amount=D(1), quote=pick)])
    assert picks.reason_errors(feature) == ["UV: Vui lòng nhập lý do sửa giá hóa chất."]
    item = QuotePick(code="BGMH-2026-00001", price=D(100), items=CostItems(labor=D(100)))
    extra = TcdnDyeingInput(item_quote=item, extra_cost=None)
    assert picks.reason_errors(extra) == []


def _coating_file() -> QuoteFileRequest:
    """Sheet Coating with the layout of the plant file: names in row 1 (CC..) and row 4 (CC..), parts K.., G/Y CB."""
    width = 142
    top, head = [None] * width, [None] * width
    head[0], head[1], head[5], head[79] = "STT", "Mã SO", "TÊN HÀNG SY (Nếu có)", "G/Y Keo"
    columns = {"L-707K": 35, "H2O": 37, "E-860": 38, "CT-66L": 42, "WP20": 44, "Toluene": 56, "JS-177T": 71}
    for name, col in columns.items():
        top[col + 70] = name
        head[col + 70] = name
    rows = [top, [None] * width, [None] * width, head]
    first = [None] * width
    first[1], first[3], first[5], first[6], first[77], first[79] = (
        "CT-390",
        "E-LAND WORLD",
        "CM60/2 X CM16 PLAIN",
        "PU 2 TIME",
        5471.03,
        100,
    )
    first[35], first[37], first[38] = 60, 40, 3
    second = [None] * width
    second[79], second[42], second[44], second[56], second[71] = 65, 2, 10, 30, 55
    rows += [first, second]
    rows[1][0] = "Coating: tráng keo"
    return QuoteFileRequest(file=xlsx([], "bao-gia.xlsx", sheets={"Coating": rows}))


def _seed_quotes() -> None:
    seed_master()
    ChemicalPriceListRepository().add(_price_list())
    from backend.features.woven_costing.models.enums import CustomerTeam
    from backend.features.woven_costing.models.master import Customer
    from backend.features.woven_costing.repositories.master_repository import CustomerRepository

    CustomerRepository().add(Customer(customer_code="ELAN", name="ELAND WORLD", team=CustomerTeam.FS1))


def test_ac147_ac158_import_file_keeps_codes_and_matches_customers() -> None:
    _seed_quotes()
    with as_user(QUOTER):
        preview = PreviewQuoteFileService().handle(_coating_file())
        assert preview.total == 1 and preview.unmatched == []
        diff = preview.differences[0]
        assert diff.code == "CT-390" and diff.reason == "App tính đủ mọi hóa chất trong toa"
        assert abs(diff.app_price - D("8724.07")) < D("0.05")  # type: ignore[operator]
        saved = ImportQuoteFileService().handle(_coating_file())
        assert saved.total == 1
        listed = ListChemicalQuotesService().handle(ChemicalQuoteListRequest(kind=QuoteKind.COATING))
        row = listed.rows[0]
        assert row.quote_code == "CT-390" and row.status == QuoteStatus.APPROVED and row.customer_name == "ELAND WORLD"
        assert len(row.layers) == 2
        again = PreviewQuoteFileService().handle(_coating_file())
        assert again.total == 0 and again.skipped == 1


def test_ac151_ac157_request_quote_approve_and_price_into_the_costsheet() -> None:
    _seed_quotes()
    with as_user(SALES_FS1):
        created = CreateCostsheetService(today=TODAY).handle(create_request(dye_plant=DyePlant.TCDN))
        tcdn = TcdnDyeingInputDTO(dye_material="Poly", color_level="Dark",
                                  extra_stages=[TcdnStageInputDTO(name="Coating", chemical_price=None)])  # fmt: skip
        SaveDraftService(today=TODAY).handle(full_input(created, tcdn_dyeing=tcdn))
        CreateQuoteRequestService().handle(CreateQuoteRequestRequest(
            doc_id=created.id, target="Coating", target_index=0, quote_kind=QuoteKind.COATING, tcfno="EM35790026",
            sy_item="SN04", customer_name="Ichimura Sangyo"))  # fmt: skip
        with pytest.raises(AppError, match="Phiếu còn yêu cầu báo giá YCBG-"):
            SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=created.id))
    request = QuoteRequestRepository().list_all()[0]
    with as_user(QUOTER):
        layers = [QuoteLayerDTO(glue_gy=layer.glue_gy, lines=[RecipeLineDTO(chemical=ln.chemical, amount=ln.amount)
                                                              for ln in layer.lines]) for layer in CT390]  # fmt: skip
        saved = SaveChemicalQuoteService().handle(ChemicalQuoteRequest(quote=ChemicalQuoteInputDTO(
            kind=QuoteKind.COATING, sy_item="SN04", treatment="PU", request_no=request.request_no, layers=layers)))  # fmt: skip
        assert saved.quote.quote_code == "CT-001"
        SubmitQuotesService().handle(SubmitQuotesRequest(target=QuoteTarget.CHEMICAL, quote_ids=[saved.quote.id]))
        with pytest.raises(AppError, match="Chỉ Trưởng ngành TCDN được duyệt báo giá."):
            ReviewQuotesService().handle(ReviewQuotesRequest(target=QuoteTarget.CHEMICAL, action=ReviewAction.APPROVE,
                                                             quote_ids=[saved.quote.id]))  # fmt: skip
    assert QuoteRequestRepository().list_all()[0].status == QuoteRequestStatus.WAITING
    with as_user(PLANT_HEAD):
        ReviewQuotesService().handle(ReviewQuotesRequest(target=QuoteTarget.CHEMICAL, action=ReviewAction.APPROVE,
                                                         quote_ids=[saved.quote.id]))  # fmt: skip
    answered = QuoteRequestRepository().list_all()[0]
    assert answered.status == QuoteRequestStatus.DONE and answered.applied and answered.answer_code == "CT-001"
    sheet = CostsheetRepository().get(created.id)
    assert sheet is not None
    stage = sheet.tcdn_dyeing.extra_stages[0]
    assert stage.quote is not None and stage.quote.code == "CT-001"
    assert abs(stage.chemical_price - D("8724.07")) < D("0.05")  # type: ignore[operator]
    with as_user(SALES_FS1):
        options = ListQuoteOptionsService().handle(QuoteOptionsRequest(kind=QuoteKind.COATING, tcfno="EM35790026",
                                                                        customer="Ichimura Sangyo"))  # fmt: skip
        assert [o.code for o in options.options] == ["CT-001"]
        picked = PickQuoteService().handle(PickQuoteRequest(code="CT-001", tcfno="EM35790026"))
        assert picked.pick.code == "CT-001"
        again = ListQuoteOptionsService().handle(QuoteOptionsRequest(kind=QuoteKind.COATING, tcfno="EM35790026"))
        assert again.suggestions[0] == "SN04"
        submitted = SubmitCostsheetService(today=TODAY).handle(CostsheetActionRequest(costsheet_id=created.id))
        assert submitted.status.value == "Chờ duyệt"
    # BR-137: editing the approved code -> version 2 draft, version 1 stays in use
    with as_user(QUOTER):
        edit = SaveChemicalQuoteService().handle(ChemicalQuoteRequest(quote=ChemicalQuoteInputDTO(
            id=saved.quote.id, kind=QuoteKind.COATING, sy_item="SN04", treatment="PU", layers=layers[:1])))  # fmt: skip
        assert edit.quote.version == 2 and edit.quote.status == QuoteStatus.DRAFT
        view = GetChemicalQuoteService().handle(GetQuoteRequest(quote_id=saved.quote.id))
        assert [v.in_use for v in view.versions] == [True, False]
    with as_user(PLANT_HEAD):
        ReviewQuotesService().handle(ReviewQuotesRequest(target=QuoteTarget.CHEMICAL, action=ReviewAction.STOP,
                                                         quote_ids=[saved.quote.id]))  # fmt: skip
    with as_user(SALES_FS1):
        gone = ListQuoteOptionsService().handle(QuoteOptionsRequest(kind=QuoteKind.COATING))
        assert gone.options == []


def test_ac147_repeated_code_in_the_file_does_not_shift_the_next_codes() -> None:
    """Fix 2026-12-03 (real file: CT-325 written twice): the repeated line gets a code after every code of the file."""
    from backend.features.woven_costing.models.chemical_quote import ImportedQuote, QuoteFileContent

    items = [ImportedQuote(kind=QuoteKind.FEATURE, code=c, sy_item=s, manual_price_vnd=D(1))
             for c, s in (("DB-001", "A"), ("DB-002", "B"), ("DB-002", "C"), ("DB-003", "D"))]  # fmt: skip
    business = ChemicalQuoteBusiness()
    plan = business.plan_import(
        QuoteFileContent(quotes=items), _price_list(), None, None, [], {}, [],
        lambda item, names, code, customer: ChemicalQuote(quote_code=code, kind=item.kind, sy_item=item.sy_item,
                                                          manual_price_vnd=item.manual_price_vnd),
    )  # fmt: skip
    assert [(q.quote_code, q.sy_item) for q in plan.quotes] == [
        ("DB-001", "A"), ("DB-002", "B"), ("DB-004", "C"), ("DB-003", "D")]  # fmt: skip
    assert ChemicalQuoteBusiness().match_customer("TẤT CẢ K.HÀNG", ["ICHIMURA"]) == ("", True)


def test_ac156_item_quote_numbers_and_process_quoter_only() -> None:
    _seed_quotes()
    stage = ItemStageDTO(workshop="Nhuộm", stage="Pretreatment", minutes=D(45), output_m=D(1000))
    request = ItemQuoteRequest(quote=ItemQuoteInputDTO(item_code="TL1878.04.14", weft_density_greige=D(106),
                                                       weft_density_finished=D(128), stages=[stage]))  # fmt: skip
    with as_user(QUOTER), pytest.raises(AppError):
        SaveItemQuoteService().handle(request)
    with as_user(PROCESS_QUOTER):
        saved = SaveItemQuoteService().handle(request)
    assert saved.quote.item_quote_no.startswith("BGMH-") and saved.quote.item_quote_no.endswith("-00001")
    assert abs(saved.quote.result.total - D("175.09")) < D("0.01")
    pick = QuotePickDTO(code=saved.quote.item_quote_no, price=saved.quote.result.total)
    assert pick.code
