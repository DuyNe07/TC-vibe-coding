"""Fix 2026-12-23 (BR-86): a fabric yarn already made of a carbon and a main yarn ("WHITE C 20D + DTY 75D/36F/1") is one
Se line of its own; before, both parts were joined to the plain 75D yarn and its whole quantity became "75D + CB"
(CS-ABLE-2026-00022, fabric EM04150201)."""

from decimal import Decimal

from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.models.costsheet_input import YarnLine
from backend.features.woven_costing.models.enums import YarnDirection

D = Decimal
WARP, WEFT = YarnDirection.WARP, YarnDirection.WEFT
BLEND = "WHITE C 20D + DTY 75D/36F/1 - 400T/M HIM"
DTY, CARBON_YARN = "DTY 75D/36F/1 HIM", "WHITE CACBON 20D/3F/1"


def _yarn(
    seq: int, raw: str, spec: str, raw_rate: str, direction: YarnDirection = WARP, twisted: bool = True
) -> YarnLine:
    return YarnLine(direction=direction, seq=seq, yarn_name=raw, source_yarn_name=spec, twist_tpm="400T/M",
                    ratio=D("0.1"), raw_rate=D(raw_rate), is_twisted=twisted)  # fmt: skip


def _se(lines: list[YarnLine], kg: list[str]) -> list[tuple[str, str, int | None, Decimal]]:
    estimates = {(y.direction.value, y.seq): D(k) for y, k in zip(lines, kg, strict=True)}
    return [(t.direction, t.count, t.twist, t.quantity_kg) for t in HintBusiness().suggest_twist_lines(lines, estimates)]


def _em04150201(direction: YarnDirection = WARP) -> list[YarnLine]:
    return [
        _yarn(1, DTY, BLEND, "78.05", direction),
        _yarn(2, DTY, "DTY 75D/36F/1 - 400T/M HIM", "100", direction),
        _yarn(3, CARBON_YARN, BLEND, "21.95", direction),
    ]


def test_blended_carbon_yarn_is_its_own_se_line() -> None:
    assert _se(_em04150201(), ["6.95", "969.85", "1.96"]) == [
        ("Dọc", "75D + CB", 400, D("8.91")),
        ("Dọc", "75D", 400, D("969.85")),
    ]


def test_blended_carbon_yarn_in_the_weft_too() -> None:
    assert _se(_em04150201(WEFT), ["6.95", "969.85", "1.96"]) == [
        ("Ngang", "75D + CB", 400, D("8.91")),
        ("Ngang", "75D", 400, D("969.85")),
    ]


def test_separate_carbon_yarn_goes_to_a_main_yarn_without_carbon() -> None:
    lines = [*_em04150201(), _yarn(4, CARBON_YARN, "WHITE C 20D/3F/1 - 400T/M", "100")]
    assert _se(lines, ["6.95", "40", "1.96", "11"]) == [
        ("Dọc", "75D + CB", 400, D("59.91")),
    ]  # the separate carbon joins the plain 75D: both groups are then "75D + CB" 400 -> one line


def test_only_the_main_part_of_a_blend_ticked_se_keeps_its_count() -> None:
    lines = _em04150201()
    lines[2] = lines[2].model_copy(update={"is_twisted": False})
    assert _se(lines, ["6.95", "969.85", "0"]) == [("Dọc", "75D", 400, D("976.80"))]


def test_carbon_that_is_a_yarn_of_its_own_still_joins_the_best_main_yarn() -> None:
    lines = [
        _yarn(1, CARBON_YARN, "WHITE C 20D/3F/1 - 400T/M", "100"),
        _yarn(2, DTY, "DTY 75D/36F/1 - 400T/M HIM", "100"),
        _yarn(3, "DTY 150D/48F/1 HIM", "DTY 150D/48F/1 - 400T/M HIM", "100"),
    ]
    assert _se(lines, ["11", "44", "6000"]) == [
        ("Dọc", "75D + CB", 400, D(55)),
        ("Dọc", "150D", 400, D(6000)),
    ]
