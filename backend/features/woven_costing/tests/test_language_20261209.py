"""Extension 2026-12-09 (b): Tiếng Việt / English (UC-102, 4.40, BR-177..BR-182)."""

from io import BytesIO

from openpyxl import Workbook, load_workbook

from backend.core.base import EmptyRequest, FileDownloadDTO, MimeType
from backend.features.woven_costing.builders.localize_builders import localize_workbook
from backend.features.woven_costing.business.email_business import EmailBusiness, bilingual
from backend.features.woven_costing.business.translation_business import TranslationBusiness, english_number
from backend.features.woven_costing.business.translation_texts import EN_TEXTS
from backend.features.woven_costing.dto.language_dto import AppLanguage, SetLanguageRequest
from backend.features.woven_costing.dto.list_dto import ListCostsheetsRequest
from backend.features.woven_costing.models.email import SEPARATOR, EmailType, MailNotice
from backend.features.woven_costing.repositories.user_language_repository import UserLanguageRepository
from backend.features.woven_costing.services.export_costsheets_service import ExportCostsheetsService
from backend.features.woven_costing.services.get_my_language_service import GetMyLanguageService
from backend.features.woven_costing.services.get_translations_service import GetTranslationsService
from backend.features.woven_costing.services.set_my_language_service import SetMyLanguageService
from backend.features.woven_costing.tests.helpers import as_user, user

ENGLISH = TranslationBusiness(AppLanguage.EN)


def _xlsx(rows: list[list[object]], title: str = "Danh sách") -> FileDownloadDTO:
    book = Workbook()
    sheet = book.active
    sheet.title = title
    for row in rows:
        sheet.append(row)
    out = BytesIO()
    book.save(out)
    return FileDownloadDTO(filename="x.xlsx", content=out.getvalue(), mime_type=MimeType.XLSX)


# ---- UC-102 / 4.40 -----------------------------------------------------------------------------------------------
def test_uc102_language_is_kept_per_user_and_defaults_to_vietnamese() -> None:
    with as_user(user("fs", "SALES")):
        assert GetMyLanguageService().handle(EmptyRequest()).language == AppLanguage.VI  # never chose
        SetMyLanguageService().handle(SetLanguageRequest(language=AppLanguage.EN))
        assert GetMyLanguageService().handle(EmptyRequest()).language == AppLanguage.EN  # kept (AC-218)
        SetMyLanguageService().handle(SetLanguageRequest(language=AppLanguage.EN))  # same choice: no second row
    with as_user(user("xuanttt", "SO")):
        assert GetMyLanguageService().handle(EmptyRequest()).language == AppLanguage.VI  # others unchanged
    assert len(UserLanguageRepository().list_all()) == 1
    assert UserLanguageRepository().language_of("FS") == AppLanguage.EN  # user names compared without case
    assert UserLanguageRepository().language_of(None) == AppLanguage.VI


# ---- BR-177 / BR-182 ---------------------------------------------------------------------------------------------
def test_br177_br182_fixed_texts_patterns_and_unknown_texts() -> None:
    assert ENGLISH.text("Lưu nháp") == "Save draft"
    assert ENGLISH.text("Nháp") == "Draft"
    assert ENGLISH.text('Ô E12: sợi "CVC 40/1" chưa có giá.') == 'Cell E12: yarn "CVC 40/1" has no price.'
    assert ENGLISH.text("Chưa nhập đủ: Khách hàng, Mã vải") == "Missing: Customer, Fabric code"
    assert ENGLISH.text("xin chào các bạn") == "xin chào các bạn"  # not in the dictionary: stays Vietnamese
    assert ENGLISH.text("") == ""


def test_br177_vietnamese_changes_nothing() -> None:
    vietnamese = TranslationBusiness(AppLanguage.VI)
    for text in ("Lưu nháp", "Giá bán 28.380,50", "Đã lưu 12 dòng."):
        assert vietnamese.text(text) == text
    assert TranslationBusiness("không rõ").language == AppLanguage.VI


def test_br177_names_typed_by_users_stay_as_they_are() -> None:
    text = "Costsheet CS-ASTY-2026-00012 v2 của Nguyễn Văn A đang chờ anh/chị duyệt."
    assert ENGLISH.text(text) == "Costsheet CS-ASTY-2026-00012 v2 by Nguyễn Văn A is waiting for your approval."


def test_br178_numbers_the_english_way() -> None:
    assert english_number("28.380 và 18,46% và 25.860,50") == "28,380 và 18.46% và 25,860.50"
    assert english_number("09/12/2026 CS-ASTY-2026-00012 v1.2") == "09/12/2026 CS-ASTY-2026-00012 v1.2"
    assert ENGLISH.text("20,0%") == "20.0%"
    assert ENGLISH.number("1.234,5") == "1,234.5"
    assert TranslationBusiness().number("1.234,5") == "1.234,5"


def test_br182_dictionary_is_the_approved_one() -> None:
    texts = GetTranslationsService().handle(EmptyRequest()).texts
    assert len(texts) > 2000
    assert EN_TEXTS["Trang chủ"] == "Home"
    assert "Xác nhận giá sợi hôm nay" not in EN_TEXTS  # rows marked "Không dịch" (history notes) are left out
    assert not any("\\n" in en for en in EN_TEXTS.values())  # line breaks are real line breaks


# ---- BR-179 ------------------------------------------------------------------------------------------------------
def test_br179_workbook_in_english_keeps_numbers_and_unknown_texts() -> None:
    file = _xlsx([["Số phiếu", "Trạng thái", "Khách hàng", "Đơn giá"], ["CS-1", "Nháp", "AS'TY INC", 28380.5]])
    done = load_workbook(BytesIO(localize_workbook(file, ENGLISH.text).content))
    sheet = done.worksheets[0]
    assert sheet.title == ENGLISH.text("Danh sách")[:31]
    assert [c.value for c in sheet[2]] == ["CS-1", "Draft", "AS'TY INC", 28380.5]
    assert sheet["B1"].value == ENGLISH.text("Trạng thái") != "Trạng thái"


def test_br179_export_follows_the_person_who_clicks() -> None:
    with as_user(user("fs", "SALES")):
        vietnamese = load_workbook(BytesIO(ExportCostsheetsService().handle(ListCostsheetsRequest()).content))
        SetMyLanguageService().handle(SetLanguageRequest(language=AppLanguage.EN))
        english = load_workbook(BytesIO(ExportCostsheetsService().handle(ListCostsheetsRequest()).content))
    vi_head = [c.value for c in vietnamese.worksheets[0][1]]
    en_head = [c.value for c in english.worksheets[0][1]]
    assert len(vi_head) == len(en_head) and vi_head != en_head
    assert en_head == [ENGLISH.text(v) if isinstance(v, str) else v for v in vi_head]


# ---- BR-180 ------------------------------------------------------------------------------------------------------
def test_br180_approval_emails_are_bilingual() -> None:
    notice = MailNotice(email_type=EmailType.JOB_DECIDED, subject="[Tính giá vải dệt] Phiếu gia công GC-1 bị trả lại",
                        intro="Phiếu gia công GC-1 bị trả lại bởi Trần Xuân.", reason_label="Lý do trả lại",
                        reason="Thiếu OC")  # fmt: skip
    both = bilingual(notice)
    assert both.subject == "[Tính giá vải dệt] Dyeing job GC-1 returned / Phiếu gia công GC-1 bị trả lại"
    assert both.english is not None and both.english.intro == "Dyeing job GC-1 was returned by Trần Xuân."
    assert both.english.reason == "Thiếu OC"  # typed by the user: as it is in both parts
    html = both.mail_content("Kính gửi anh/chị A,", "", "Dear A,").to_html()
    assert html.index("Dear A,") < html.index(SEPARATOR) < html.index("Kính gửi anh/chị A,")
    assert html.count("Thiếu OC") == 2


def test_br180_other_emails_stay_vietnamese() -> None:
    notice = EmailBusiness().price_list_new("T12/2026", None, 3, 1)  # E-11
    assert notice.english is None and " / " not in notice.subject
    assert SEPARATOR not in notice.mail_content("Kính gửi anh/chị,", "").to_html()
