"""Extension 2026-12-04: Ngang yarns twisted together into one ply yarn (BR-159, AC-174..AC-180).

EF15690111: EC 75D + EY 75D, same twist, same ratio, each the whole fabric yarn row -> one Se line "75D/2" and cone
"75D/2" (before: "75D"). A yarn split over 2 rows of 50% (TC 45/2) stays one yarn; warp lines do not change."""

from decimal import Decimal

from backend.features.woven_costing.builders.demand_chain_builder import warning_section
from backend.features.woven_costing.business.cone_business import ConeBusiness
from backend.features.woven_costing.business.hint_business import HintBusiness
from backend.features.woven_costing.models.costsheet_input import TwistLine, YarnLine
from backend.features.woven_costing.models.enums import YarnDirection

D = Decimal
WEFT, WARP = YarnDirection.WEFT, YarnDirection.WARP


def _yarn(seq: int, raw: str, ratio: str = "0.1042", raw_rate: str | None = "100", direction=WEFT,
          twist: str = "400T/M") -> YarnLine:  # fmt: skip
    return YarnLine(direction=direction, seq=seq, yarn_name=raw, source_yarn_name=f"{raw} - {twist}",
                    twist_tpm=twist, ratio=D(ratio), raw_rate=None if raw_rate is None else D(raw_rate),
                    is_twisted=True)  # fmt: skip


def _estimates(lines: list[YarnLine], kg: list[str]) -> dict[tuple[str, int], Decimal]:
    return {(line.direction.value, line.seq): D(k) for line, k in zip(lines, kg, strict=True)}


def _se(lines: list[YarnLine], kg: list[str]) -> list[tuple[str, str, int | None, Decimal]]:
    return [
        (t.direction, t.count, t.twist, t.quantity_kg)
        for t in HintBusiness().suggest_twist_lines(lines, _estimates(lines, kg))
    ]


# ---- AC-174: EF15690111 -> one Se line "75D/2", cone "75D/2", reminder ------------------------------------------------
def test_ac174_two_weft_75d_are_one_ply_yarn() -> None:
    yarns = [_yarn(1, "EC 75D/48F/1"), _yarn(2, "EY 75D/24F/1")]
    se = HintBusiness().suggest_twist_lines(yarns, _estimates(yarns, ["21.18", "21.52"]))
    assert [(t.direction, t.count, t.twist, t.quantity_kg) for t in se] == [("Ngang", "75D/2", 400, D("42.70"))]
    cones, _ = ConeBusiness().suggest_lines(se, yarns)
    assert [(c.count, c.quantity_kg) for c in cones] == [("75D/2", D("42.70"))]
    warnings = HintBusiness().ply_warnings(yarns, se)
    assert warnings == [
        "Sợi ngang EC 75D/48F/1, EY 75D/24F/1 được coi là se chung thành 1 sợi 75D/2. Sửa dòng Se / cone nếu không đúng."
    ]
    assert warning_section("BR-159", warnings[0]) == warning_section("BR-86", "")  # shown on the Ngành Dệt tab


def test_ac174_three_yarns_and_carbon() -> None:
    three = [_yarn(1, "EC 75D/48F/1"), _yarn(2, "EY 75D/24F/1"), _yarn(3, "DTY 75D/72F/1", ratio="0.1000")]
    assert _se(three, ["10", "10", "10"]) == [("Ngang", "75D/3", 400, D(30))]
    carbon = [_yarn(1, "EC 75D/48F/1"), _yarn(2, "EY 75D/24F/1"), _yarn(3, "WHITE CACBON 20D/3F/1", ratio="0.005")]
    assert _se(carbon, ["20", "20", "2"]) == [("Ngang", "75D/2 + CB", 400, D(42))]


# ---- AC-175: same name twice -> "150D/2" -------------------------------------------------------------------------------
def test_ac175_same_name_twice() -> None:
    yarns = [_yarn(1, "EY 150D/48F/1 FD", "0.2243"), _yarn(2, "EY 150D/48F/1 FD", "0.2243")]
    se = HintBusiness().suggest_twist_lines(yarns, _estimates(yarns, ["30", "30"]))
    assert [(t.count, t.quantity_kg) for t in se] == [("150D/2", D(60))]
    assert [c.count for c in ConeBusiness().suggest_lines(se, yarns)[0]] == ["150D/2"]


# ---- AC-176: split 50% rows and unequal ratios are unchanged -----------------------------------------------------------
def test_ac176_split_rows_and_unequal_ratios_unchanged() -> None:
    split = [_yarn(1, "TC 45/2 (65/35)", "0.2017", "50", twist="800T/M"),
             _yarn(2, "TC 45/2 (65/35)", "0.2017", "50", twist="800T/M")]  # fmt: skip
    assert _se(split, ["40", "40"]) == [("Ngang", "45/2", 800, D(80))]
    assert (
        HintBusiness().ply_warnings(split, HintBusiness().suggest_twist_lines(split, _estimates(split, ["40", "40"])))
        == []
    )
    unequal = [_yarn(1, "EC 75D/48F/1", "0.1000"), _yarn(2, "EY 75D/24F/1", "0.1380")]
    se = HintBusiness().suggest_twist_lines(unequal, _estimates(unequal, ["20", "28"]))
    assert [(t.count, t.quantity_kg) for t in se] == [("75D", D(48))]
    assert HintBusiness().ply_warnings(unequal, se) == []


# ---- AC-177: names already "/2" -> unchanged + "Kiểm tra se chung" -----------------------------------------------------
def test_ac177_names_with_ply_only_checked() -> None:
    yarns = [_yarn(1, "DTY 75D/36F/2 HIM FD", "0.2192"), _yarn(2, "HICOOL 75D/48F/2 FD", "0.2192")]
    se = HintBusiness().suggest_twist_lines(yarns, _estimates(yarns, ["30", "30"]))
    assert [(t.count, t.quantity_kg) for t in se] == [("75D/2", D(60))]
    assert HintBusiness().ply_warnings(yarns, se) == [
        "Kiểm tra se chung: sợi ngang DTY 75D/36F/2 HIM FD, HICOOL 75D/48F/2 FD cùng chi số, cùng độ săn, tỷ lệ gần bằng "
        "nhau. Sửa dòng Se nếu các sợi này se chung."
    ]


def test_ac177_fabric_name_with_ply_only_checked() -> None:
    """EF27990121 in the real data: the bought yarns say "/1" but the fabric yarn names say "75D/36F/2"."""
    yarns = [_yarn(1, "DTY 75D/36F/1 HIM FD", "0.2192"), _yarn(2, "HICOOL 75D/48F/1 FD", "0.2192")]
    yarns = [y.model_copy(update={"source_yarn_name": y.yarn_name.replace("F/1", "F/2") + " - 400T/M"}) for y in yarns]
    se = HintBusiness().suggest_twist_lines(yarns, _estimates(yarns, ["30", "30"]))
    assert [(t.count, t.quantity_kg) for t in se] == [("75D", D(60))]  # as before the change (BR-86)
    warnings = HintBusiness().ply_warnings(yarns, se)
    assert len(warnings) == 1 and warnings[0].startswith("Kiểm tra se chung: sợi ngang DTY 75D/36F/1 HIM FD")


# ---- AC-178: warp unchanged ---------------------------------------------------------------------------------------------
def test_ac178_warp_unchanged() -> None:
    yarns = [_yarn(1, "EC 75D/48F/1", direction=WARP), _yarn(2, "EY 75D/24F/1", direction=WARP)]
    assert _se(yarns, ["20", "20"]) == [("Dọc", "75D", 400, D(40))]


# ---- AC-179: stored lines (no raw rate) and edited Se lines keep their result -------------------------------------------
def test_ac179_stored_and_edited_lines_unchanged() -> None:
    stored = [_yarn(1, "EC 75D/48F/1", raw_rate=None), _yarn(2, "EY 75D/24F/1", raw_rate=None)]
    assert _se(stored, ["20", "20"]) == [("Ngang", "75D", 400, D(40))]
    yarns = [_yarn(1, "EC 75D/48F/1"), _yarn(2, "EY 75D/24F/1")]
    edited = [TwistLine(direction="Ngang", count="75D", twist=400, quantity_kg=D(40), suggested=False)]
    assert HintBusiness().ply_warnings(yarns, edited) == []  # sales edited the Se line: no reminder


def test_ac179_line_sales_already_wrote_is_not_doubled() -> None:
    """CS-TOYO-2026-00013 v2: sales had typed the Ngang line "75D/2" (the old suggestion "75D" is skipped); the new
    suggestion "75D/2" must not be added beside it (the Se kg would count twice)."""
    hints = HintBusiness()
    yarns = [_yarn(1, "EC 75D/48F/1"), _yarn(2, "EY 75D/24F/1")]
    typed = TwistLine(
        direction="Ngang", count="75D/2", twist=400, quantity_kg=D("17636.93"), suggestion_key="Ngang|75D|400"
    )
    fresh = hints.suggest_twist_lines(yarns, _estimates(yarns, ["8818.47", "8818.46"]))
    lines, _ = hints.merge_twist_lines([typed], [], ["Ngang|75D|400"], fresh)
    assert [(t.count, t.quantity_kg, t.suggested) for t in lines] == [("75D/2", D("17636.93"), False)]
