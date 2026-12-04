"""Files of phase 2 (2026-12-03): F-16 chemical price list (read + template), F-17 quote file of the TCDN plant (read
the input cells only, never the formulas), Excel exports of the quotes (F-18 Báo giá cho Sales, F-19 item quote)."""

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from backend.core.base import BaseBuilder, FileDownloadDTO, MimeType, UploadedFileDTO
from backend.features.woven_costing.builders.file_readers import number, read_raw_rows, text, to_date
from backend.features.woven_costing.exceptions import WovenFileError
from backend.features.woven_costing.models.chemical_price import ChemicalPriceList
from backend.features.woven_costing.models.chemical_quote import (
    ChemicalQuote,
    ImportedLayer,
    ImportedLine,
    ImportedQuote,
    QuoteFileContent,
)
from backend.features.woven_costing.models.enums import QuoteKind
from backend.features.woven_costing.models.item_quote import ItemQuote
from backend.shared.file_io import ExcelReader, ExcelWriter

PRICE_SHEET = "Don gia HC"
COL_NAME = "material name"
PRICE_COLUMNS = {
    "name": ("material name",), "short_name": ("name simply",), "price": ("đơn giá", "unit in erp", "unit price by vnd"),
    "currency": ("loại tiền",), "unit": ("unit",), "supplier": ("suppliers", "supplier"), "month": ("month",),
}  # fmt: skip
TEMPLATE_COLUMNS = ("Material Name", "Name Simply", "Đơn giá", "Loại tiền", "Unit", "Suppliers", "Month")
QUOTE_SHEETS = {
    "coating": QuoteKind.COATING, "santa": QuoteKind.SANTA, "bonding": QuoteKind.BONDING,
    "tinh nang dac biet": QuoteKind.FEATURE, "cation&ak": QuoteKind.DYE,
}  # fmt: skip
YARD = Decimal("0.9144")
BONDING_WIDTH_M = Decimal("1.524")  # 60 inch, column R of sheet Bonding


def _cell(row: Sequence[Any], index: int) -> Any:
    return row[index] if index < len(row) else None


def _t(row: Sequence[Any], index: int) -> str:
    return text(_cell(row, index))


def _n(row: Sequence[Any], index: int) -> Decimal | None:
    value = _cell(row, index)
    try:
        return number(value)
    except Exception:
        return None


def _sheet_names(file: UploadedFileDTO) -> list[str]:
    try:
        return ExcelReader().sheet_names(file)
    except Exception as exc:
        raise WovenFileError(f"File {file.filename} không đọc được. Hãy kiểm tra đúng file Excel (.xlsx).") from exc


class ChemicalPriceFileReaderBuilder(BaseBuilder[list[dict[str, Any]]]):
    """F-16 -> raw rows {no, name, short_name, price, currency, unit, supplier, month} (BR-132 checks them)."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> list[dict[str, Any]]:
        names = _sheet_names(self.file)
        sheet = next((n for n in names if n.strip().casefold() == PRICE_SHEET.casefold()), names[0] if names else 0)
        rows = read_raw_rows(self.file, sheet)
        header_at = next((i for i, r in enumerate(rows) if any(text(c).casefold() == COL_NAME for c in r)), None)
        if header_at is None:
            raise WovenFileError('File đơn giá hóa chất không có cột "Material Name". Hãy dùng file mẫu.')
        header = [text(c).casefold() for c in rows[header_at]]
        position = {key: next((header.index(n) for n in names_ if n in header), None)
                    for key, names_ in PRICE_COLUMNS.items()}  # fmt: skip
        if position["price"] is None:
            raise WovenFileError('File đơn giá hóa chất không có cột "Đơn giá" (hoặc "Unit in ERP").')
        out: list[dict[str, Any]] = []
        for offset, row in enumerate(rows[header_at + 1 :], start=header_at + 2):
            item: dict[str, Any] = {"no": offset}
            for key, index in position.items():
                value = _cell(row, index) if index is not None else None
                if key == "price":
                    item[key] = self._price(value)
                else:
                    item[key] = text(value)
            out.append(item)
        return out

    def _price(self, value: Any) -> Decimal | str | None:
        if value is None or text(value) == "":
            return None
        try:
            return number(value)
        except Exception:
            return text(value)


class ChemicalPriceTemplateBuilder(BaseBuilder[FileDownloadDTO]):
    """F-16 template filled with a price list, column "Loại tiền" already filled (user choice 6a)."""

    def __init__(self, price_list: ChemicalPriceList | None) -> None:
        self.price_list = price_list

    def build(self) -> FileDownloadDTO:
        rows = [
            {"Material Name": r.name, "Name Simply": r.short_name, "Đơn giá": float(r.base_price),
             "Loại tiền": r.currency.value, "Unit": r.unit, "Suppliers": r.supplier, "Month": r.month}
            for r in (self.price_list.rows if self.price_list else [])
        ] or [dict.fromkeys(TEMPLATE_COLUMNS)]  # fmt: skip
        day = f"{self.price_list.effective_from:%Y%m%d}" if self.price_list else "mau"
        content = ExcelWriter().write({PRICE_SHEET: rows})
        return FileDownloadDTO(filename=f"don-gia-hoa-chat-{day}.xlsx", content=content, mime_type=MimeType.XLSX)


class QuoteFileReaderBuilder(BaseBuilder[QuoteFileContent]):
    """F-17 [BÁO GIÁ TCDN] - BÁO GIÁ HÓA CHẤT.xlsx -> the quotes of the sheets Coating, Santa, Bonding, Tinh Nang Dac
    Biet and Cation&AK, as written (UC-75)."""

    def __init__(self, file: UploadedFileDTO) -> None:
        self.file = file

    def build(self) -> QuoteFileContent:
        content = QuoteFileContent(file_name=self.file.filename)
        sheets = {n.strip().casefold(): n for n in _sheet_names(self.file)}
        found = False
        for key, kind in QUOTE_SHEETS.items():
            if key not in sheets:
                continue
            found = True
            rows = read_raw_rows(self.file, sheets[key])
            reader = {
                QuoteKind.COATING: self._coating, QuoteKind.SANTA: self._santa, QuoteKind.BONDING: self._bonding,
                QuoteKind.FEATURE: self._feature, QuoteKind.DYE: self._dye,
            }[kind]  # fmt: skip
            reader(rows, content)
        if not found:
            raise WovenFileError("File không có sheet Coating / Santa / Bonding / Tinh Nang Dac Biet / Cation&AK.")
        return content

    def _header(self, rows: list[list[Any]], first: str, second: str) -> int | None:
        return next((i for i, r in enumerate(rows)
                     if _t(r, 0).casefold() == first and _t(r, 1).casefold() == second), None)  # fmt: skip

    def _names(self, rows: list[list[Any]], header: int, start: int, count: int, offset: int) -> list[list[str]]:
        """Candidate names of the chemical columns: short name of the header row then the full name of row 1."""
        top = rows[0] if rows else []
        out = []
        for i in range(start, start + count):
            names = [_t(rows[header], i + offset), _t(top, i + offset)]
            out.append([n for n in dict.fromkeys(names) if n])
        return out

    def _coating(self, rows: list[list[Any]], content: QuoteFileContent) -> None:
        header = self._header(rows, "stt", "mã so")
        if header is None:
            return
        first, last = 10, 71  # K..BT parts; chemical names in CC..EL (offset 70)
        names = self._names(rows, header, first, last - first + 1, 70)
        current: ImportedQuote | None = None
        for number_, row in enumerate(rows[header + 1 :], start=header + 2):
            glue = _n(row, 79)  # CB G/Y keo
            if glue is None:
                continue
            lines = [ImportedLine(names=names[i - first], amount=_n(row, i)) for i in range(first, last + 1)
                     if (_n(row, i) or 0) > 0]  # fmt: skip
            layer = ImportedLayer(glue_gy=glue, lines=lines)
            if _t(row, 5):
                current = ImportedQuote(
                    kind=QuoteKind.COATING, code=_t(row, 1), row=number_, customer=_t(row, 3), tc_item=_t(row, 4),
                    sy_item=_t(row, 5), treatment=_t(row, 6), process=_t(row, 7), machine=_t(row, 8),
                    speed=_t(row, 9), note=_t(row, 73), note2=_t(row, 74), updated_on=to_date(_cell(row, 75)),
                    file_price_vnd=_n(row, 77), layers=[layer],
                )  # fmt: skip
                content.quotes.append(current)
            elif current is not None:
                current.layers.append(layer)

    def _bonding(self, rows: list[list[Any]], content: QuoteFileContent) -> None:
        header = self._header(rows, "stt", "mã so")
        if header is None:
            return
        names = self._names(rows, header, 9, 3, 9)  # parts J..L, names S..U
        for number_, row in enumerate(rows[header + 1 :], start=header + 2):
            if not (_t(row, 4) or _t(row, 1)):
                continue
            lines = [ImportedLine(names=names[i - 9], amount=_n(row, i)) for i in range(9, 12) if (_n(row, i) or 0) > 0]
            content.quotes.append(ImportedQuote(
                kind=QuoteKind.BONDING, code=_t(row, 1), row=number_, tc_item=_t(row, 3), sy_item=_t(row, 4),
                treatment=_t(row, 5), process=_t(row, 6), speed=_t(row, 7), viscosity=_t(row, 8), note=_t(row, 12),
                updated_on=to_date(_cell(row, 13)), file_price_vnd=_n(row, 15), glue_g_m2=self._glue(row),
                layers=[ImportedLayer(lines=lines)],
            ))  # fmt: skip

    def _glue(self, row: Sequence[Any]) -> Decimal | None:
        """Gam keo / m2 (column Q); a row with only gam keo / m (column R, khổ 60 inch) -> R / 1,524."""
        per_m2 = _n(row, 16)
        if per_m2:
            return per_m2
        per_m = _n(row, 17)
        return per_m / BONDING_WIDTH_M if per_m else None

    def _santa(self, rows: list[list[Any]], content: QuoteFileContent) -> None:
        header = self._header(rows, "stt", "mã so")
        if header is None:
            return
        names = self._names(rows, header, 9, 2, 6)  # g/l J..K, names P..Q
        for number_, row in enumerate(rows[header + 1 :], start=header + 2):
            if not (_t(row, 4) or _t(row, 1)):
                continue
            lines = [ImportedLine(names=names[i - 9], amount=_n(row, i)) for i in range(9, 11) if (_n(row, i) or 0) > 0]
            content.quotes.append(ImportedQuote(
                kind=QuoteKind.SANTA, code=_t(row, 1), row=number_, tc_item=_t(row, 3), sy_item=_t(row, 4),
                treatment=_t(row, 5), process=_t(row, 6), note=_t(row, 7), speed=_t(row, 8),
                updated_on=to_date(_cell(row, 11)), file_price_vnd=_n(row, 13), yards_per_100l=_n(row, 14),
                note2=_t(row, 17), layers=[ImportedLayer(lines=lines)],
            ))  # fmt: skip

    def _feature(self, rows: list[list[Any]], content: QuoteFileContent) -> None:
        header = self._header(rows, "stt", "mã so")
        if header is None:
            return
        for number_, row in enumerate(rows[header + 1 :], start=header + 2):
            if not (_t(row, 1) or _t(row, 5)):
                continue
            content.quotes.append(ImportedQuote(
                kind=QuoteKind.FEATURE, code=_t(row, 1), row=number_, customer=_t(row, 3), tc_item=_t(row, 4),
                sy_item=_t(row, 5), treatment=_t(row, 6), stage=_t(row, 7), manual_price_vnd=_n(row, 8),
                file_price_vnd=_n(row, 8), updated_on=to_date(_cell(row, 10)),
            ))  # fmt: skip

    def _dye(self, rows: list[list[Any]], content: QuoteFileContent) -> None:
        """BR-147 sheet Cation&AK: one recipe = process + item + colour + BT no.; lines without item are skipped."""
        header = next((i for i, r in enumerate(rows) if _t(r, 0).casefold() == "quy trình"), None)
        if header is None:
            return
        groups: dict[tuple[str, str, str, str], ImportedQuote] = {}
        skipped = 0
        for number_, row in enumerate(rows[header + 1 :], start=header + 2):
            if not _t(row, 9):
                continue
            if not _t(row, 5):
                skipped += 1
                continue
            key = (_t(row, 0), _t(row, 5), _t(row, 6), _t(row, 7))
            quote = groups.get(key)
            if quote is None:
                quote = ImportedQuote(kind=QuoteKind.DYE, row=number_, standard_process=_t(row, 0), item_code=_t(row, 5),
                                      color=_t(row, 6), recipe_no=_t(row, 7), sy_item=_t(row, 5),
                                      weight_g_m=_n(row, 12), file_price_vnd=_n(row, 28),
                                      layers=[ImportedLayer()])  # fmt: skip
                groups[key] = quote
                content.quotes.append(quote)
            quote.layers[0].lines.append(ImportedLine(names=[_t(row, 9)], amount=_n(row, 10), unit=_t(row, 11),
                                                      bath=_t(row, 8)))  # fmt: skip
        if skipped:
            content.warnings.append(f"Cation&AK: {skipped} dòng thiếu mã hàng (Item Name) được bỏ qua.")


class ChemicalQuotesExportBuilder(BaseBuilder[FileDownloadDTO]):
    """UC-80 "Xuất Excel" of the quote lines being shown."""

    def __init__(self, quotes: Sequence[ChemicalQuote], file_name: str) -> None:
        self.quotes = quotes
        self.file_name = file_name

    def build(self) -> FileDownloadDTO:
        rows = [
            {"Mã": q.quote_code, "Loại": q.kind.value, "Phiên bản": q.version, "Khách hàng": q.customer_name or "Tất cả",
             "Tên hàng TC": q.tc_item, "Tên hàng SY": q.sy_item, "Gia công / Tính năng": q.treatment,
             "Quy trình": q.process, "Mã hàng": q.item_code, "Màu": q.color, "Số bài thuốc": q.recipe_no,
             "Đơn giá (đ/m)": float(q.result.price_vnd) if q.result.price_vnd is not None else None,
             "USD/m": float(q.result.price_usd) if q.result.price_usd is not None else None,
             "Ngày cập nhật": q.updated_on, "Trạng thái": "Chưa đủ toa" if q.result.incomplete else q.status.value}
            for q in self.quotes
        ] or [{"Mã": None}]  # fmt: skip
        return FileDownloadDTO(filename=self.file_name, content=ExcelWriter().write({"Bao gia hoa chat": rows}),
                               mime_type=MimeType.XLSX)  # fmt: skip


class SalesQuoteBuilder(BaseBuilder[FileDownloadDTO]):
    """F-18 "Báo giá cho Sales" (sheet Báo giá of the file): order info + one line per quote code (BR-136)."""

    def __init__(self, info: dict[str, Any], quotes: Sequence[ChemicalQuote], rate: Decimal, file_name: str) -> None:
        self.info = info
        self.quotes = quotes
        self.rate = rate
        self.file_name = file_name

    def build(self) -> FileDownloadDTO:
        lines = []
        total_usd = Decimal(0)
        for number_, q in enumerate(self.quotes, start=1):
            vnd = q.result.price_vnd or Decimal(0)
            usd = vnd / self.rate if self.rate else Decimal(0)
            total_usd += usd
            lines.append({"STT": number_, "Mã SO": q.quote_code, "Công đoạn": q.kind.value,
                          "Gia công / Tính năng": q.treatment, "Chi phí hóa chất (VND/mét)": float(vnd),
                          "Chi phí hóa chất (USD/mét)": float(usd), "Chi phí hóa chất (VND/yard)": float(vnd * YARD),
                          "Chi phí hóa chất (USD/yard)": float(usd * YARD), "Ghi chú": q.note})  # fmt: skip
        info = [{"Mục": k, "Nội dung": v} for k, v in self.info.items()]
        info.append({"Mục": "Tỷ giá (VND/USD)", "Nội dung": float(self.rate)})
        info.append({"Mục": "Đơn giá hóa chất (USD/mét)", "Nội dung": float(total_usd)})
        data = {"Bao gia": info, "Chi tiet": lines or [{"STT": None}]}
        return FileDownloadDTO(filename=self.file_name, content=ExcelWriter().write(data), mime_type=MimeType.XLSX)


class ItemQuoteExportBuilder(BaseBuilder[FileDownloadDTO]):
    """F-19 one item quote like one sheet of "BAO GIA TUNG MAT HANG": header, stage table, total, chemicals."""

    def __init__(self, quote: ItemQuote) -> None:
        self.quote = quote

    def build(self) -> FileDownloadDTO:
        q, r = self.quote, self.quote.result
        head = [
            {"Mục": "Số báo giá", "Nội dung": f"{q.item_quote_no} v{q.version}"},
            {"Mục": "Mã hàng", "Nội dung": q.item_code}, {"Mục": "Số OC", "Nội dung": q.oc_no},
            {"Mục": "Khách hàng", "Nội dung": q.customer_name},
            {"Mục": "Tỷ giá", "Nội dung": float(r.exchange_rate) if r.exchange_rate else None},
            {"Mục": "Mật độ ngang mộc / TP", "Nội dung": f"{q.weft_density_greige} / {q.weft_density_finished}"},
            {"Mục": "Độ co", "Nội dung": float(r.shrinkage)}, {"Mục": "Quy trình sản xuất", "Nội dung": q.process_text},
            {"Mục": "Tổng (VNĐ/m)", "Nội dung": float(r.total)},
            {"Mục": "Tổng (USD/m)", "Nội dung": float(r.usd) if r.usd is not None else None},
        ]  # fmt: skip
        stages = []
        for stage, res in zip(q.stages, r.stages, strict=False):
            i = res.items
            stages.append({"Công đoạn": stage.stage, "Xưởng": stage.workshop, "Thời gian sx (phút)": float(stage.minutes or 0),
                           "Sản lượng (m)": float(stage.output_m or 0), "Tiêu hao": float(res.loss_rate),
                           "Chia co": "Có" if res.divide_shrink else "Không", "Nhân công": float(i.labor),
                           "Khấu hao": float(i.depreciation), "Điện": float(i.power), "Nhiên liệu": float(i.fuel),
                           "Vật tư": float(i.material), "CPQL": float(i.overhead), "Chi phí hóa chất": float(i.chemical),
                           "Tổng (VNĐ)": float(res.total), "USD": float(res.usd) if res.usd is not None else None})  # fmt: skip
        t = r.items
        stages.append({"Công đoạn": "Tổng", "Nhân công": float(t.labor), "Khấu hao": float(t.depreciation),
                       "Điện": float(t.power), "Nhiên liệu": float(t.fuel), "Vật tư": float(t.material),
                       "CPQL": float(t.overhead), "Chi phí hóa chất": float(t.chemical), "Tổng (VNĐ)": float(r.total),
                       "USD": float(r.usd) if r.usd is not None else None})  # fmt: skip
        chemicals = [
            {"Công đoạn": stage.stage, "Tên hóa chất": c.chemical, "Nồng độ": src.concentration,
             "Lượng hóa chất sử dụng": float(src.amount or 0), "Sản lượng": float(stage.output_m or 0),
             "Lượng hóa chất / m": float(c.per_m), "Đơn giá hóa chất": float(c.unit_price), "ĐVT": c.unit,
             "CPHC (đ/m)": float(c.amount)}
            for stage, res in zip(q.stages, r.stages, strict=False)
            for c, src in zip(res.chemicals, [x for x in stage.chemicals if x.chemical.strip()], strict=False)
        ] or [{"Công đoạn": None}]  # fmt: skip
        name = (q.item_code or q.item_quote_no)[:28] or "Bao gia"
        data = {"Thong tin": head, name: stages, "Hoa chat": chemicals}
        return FileDownloadDTO(filename=f"{q.item_quote_no}-v{q.version}.xlsx", content=ExcelWriter().write(data),
                               mime_type=MimeType.XLSX)  # fmt: skip
