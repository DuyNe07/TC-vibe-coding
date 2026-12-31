"""Home arranges the apps by the team in charge or by function."""

from frontend.core.registry import FeatureRegistry
from frontend.home.home_page import BY_FUNCTION, BY_TEAM, FUNCTIONS, OTHER, TEAMS, arrange


def test_every_app_is_shown_once_in_both_views() -> None:
    apps = FeatureRegistry.discover().visible_features()
    for view in (BY_TEAM, BY_FUNCTION):
        groups = arrange(apps, view)
        assert sorted(m.key for g in groups.values() for m in g) == sorted(m.key for m in apps)
        assert OTHER not in groups, "every app names its team and its function"


def test_the_apps_of_one_team_stand_together() -> None:
    groups = arrange(FeatureRegistry.discover().visible_features(), BY_TEAM)
    keys = {m.key for m in groups["Phòng SO"]}
    assert {"yarn_costing", "woven_costing", "so_tasks", "sewing_productivity"} <= keys
    assert next(iter(groups)) == "Phòng SO", "the biggest group first"


def test_no_spelling_is_mapped_for_nothing() -> None:
    apps = FeatureRegistry.discover().features
    assert set(TEAMS) <= {m.owner for m in apps} and set(FUNCTIONS) <= {m.group for m in apps}


def test_new_accounts_start_in_one_app_only() -> None:
    assert [m.key for m in FeatureRegistry.discover().features if m.start_here] == ["attendance"]
