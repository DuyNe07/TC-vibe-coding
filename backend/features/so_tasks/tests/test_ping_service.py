"""The scaffolded "ping" is gone: the public entry offers exactly the 23 use cases of the business document."""

from backend.features.so_tasks import SoTasksController


def test_one_action_per_use_case_and_no_ping() -> None:
    actions = SoTasksController.actions()
    codes = sorted((getattr(SoTasksController, name).__doc__ or "").split()[0] for name in actions)
    assert "ping" not in actions
    assert codes == [f"UC-{number:02d}" for number in range(1, 24)]
