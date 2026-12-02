"""How "Báo cáo sản xuất hằng ngày" appears on Home (card) and in its own sidebar menu."""

from frontend.core.feature_manifest import FeatureManifest
from frontend.features.daily_production_report.pages.approval_page import ApprovalPage
from frontend.features.daily_production_report.pages.daily_report_page import DailyReportPage
from frontend.features.daily_production_report.pages.entry_page import EntryPage
from frontend.features.daily_production_report.pages.history_import_page import HistoryImportPage
from frontend.features.daily_production_report.pages.settings_page import SettingsPage
from frontend.features.daily_production_report.pages.submission_status_page import SubmissionStatusPage

FEATURE = FeatureManifest(
    key="daily_production_report",
    title="Báo cáo sản xuất hằng ngày",
    description="Các đơn vị sản xuất tự gửi số ngày, app tính %, ghép báo cáo và soạn sẵn mail tiếng Anh để duyệt và gửi.",
    icon="🏭",
    group="Production",
    owner="PI Team - ESI",
    roles=(
        ("APPROVER", "Người duyệt"),
        ("KNIT_HCM", "Dệt kim HCM"),
        ("KNIT_DN", "Dệt kim ĐN"),
        ("WEAVING", "Dệt thoi"),
        ("DYE_HCM", "Nhuộm HCM"),
        ("SEW_XM2", "May XM2"),
        ("SEW_XM3", "May XM3"),
        ("SEW_XM5", "May XM5"),
        ("SEW_XM1VL", "May XM1 Vĩnh Long"),
        ("SPIN_1", "Sợi 1"),
        ("SPIN_4", "Sợi 4"),
        ("DYE_DN", "Nhuộm ĐN"),
    ),
    pages=(EntryPage, SubmissionStatusPage, ApprovalPage, SettingsPage, HistoryImportPage, DailyReportPage),
)
