"""How "Công việc phòng SO" appears on Home (card) and in its own sidebar menu."""

from frontend.core.feature_manifest import FeatureManifest
from frontend.features.so_tasks.pages.my_tasks_page import MyTasksPage
from frontend.features.so_tasks.pages.overview_page import OverviewPage
from frontend.features.so_tasks.pages.project_page import ProjectPage
from frontend.features.so_tasks.pages.recurring_page import RecurringPage
from frontend.features.so_tasks.pages.settings_page import SettingsPage
from frontend.features.so_tasks.pages.team_page import TeamPage
from frontend.features.so_tasks.pages.week_page import WeekPage

FEATURE = FeatureManifest(
    key="so_tasks",
    title="Công việc phòng SO",
    description="Sếp và trưởng team lập kế hoạch theo dự án, giao việc và theo dõi việc hằng ngày của từng người trong phòng SO.",
    icon="✅",
    group="Phòng SO",
    owner="Phòng SO",
    pages=(MyTasksPage, WeekPage, ProjectPage, TeamPage, RecurringPage, OverviewPage, SettingsPage),
    roles=(("QUAN_LY", "Sếp / Trưởng team"),),
)
