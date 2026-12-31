"""How "Chấm công" appears on Home (card) and in its own sidebar menu."""

from frontend.core.feature_manifest import FeatureManifest
from frontend.features.attendance.pages.data_page import AttendanceDataPage
from frontend.features.attendance.pages.import_page import AttendanceImportPage
from frontend.features.attendance.pages.my_page import MyAttendancePage
from frontend.features.attendance.pages.wrapped_page import MyWrappedPage

FEATURE = FeatureManifest(
    key="attendance",
    title="Chấm công",
    description="Xem giờ vào ra vân tay, ngày công, ngày phép từng kỳ lương và biết ngay ngày nào còn thiếu.",
    icon="🧵",
    group="Nhân sự",
    owner="AI Team",
    start_here=True,
    pages=(MyAttendancePage, MyWrappedPage, AttendanceDataPage, AttendanceImportPage),
)
