"""Screens of the scheduled jobs (backend/core/jobs): the tab "Tác vụ tự động" of the admin page (jobs of each
app: on / off, last run, run now, history) and "Lịch tự động của tôi" in the sidebar (per-user jobs: each user
switches them on for themselves and sees their own last run)."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

import streamlit as st

from backend.core.base import utc_now
from backend.core.config import get_settings
from backend.core.current_user import CurrentUser
from backend.core.exceptions import AppError
from backend.core.jobs import APP_RUNNER, Job, JobRun, JobStore, RunStatus, Scheduler, discover_jobs, local_now
from backend.core.mail import MailAccountManager
from frontend.core.components import data_table, empty_state, section_title

if TYPE_CHECKING:
    from frontend.core.base_page import BasePage

STALE_AFTER = timedelta(hours=6)  # a run still "running" after this was cut off (server restarted)
HISTORY_ROWS = 200


def _when(value: datetime | None) -> str:
    return value.astimezone(local_now().tzinfo).strftime("%d/%m/%Y %H:%M") if value else "-"


def _result(run: JobRun | None) -> str:
    if run is None:
        return "Chưa chạy lần nào"
    if run.status == RunStatus.OK:
        return f":green[Xong] lúc {_when(run.finished_at)}"
    if run.status == RunStatus.FAILED:
        return f":red[Lỗi] lúc {_when(run.finished_at)}: {run.message}"
    cut_off = utc_now() - run.created_at > STALE_AFTER
    return f":orange[{'Bị ngắt giữa chừng' if cut_off else 'Đang chạy'}] từ {_when(run.created_at)}"


def _app_titles() -> dict[str, str]:
    from frontend.core.router import get_router

    return {m.key: f"{m.icon} {m.title}" for m in get_router().registry.visible_features()}


def _run_now(job: Job, runner: str) -> None:
    with st.spinner("Đang chạy..."):
        try:
            run = Scheduler().run_now(job, runner)
        except AppError as exc:
            st.error(f"Chưa chạy được: {exc.message}", icon=":material/error:")
            return
    if run.status == RunStatus.OK:
        st.success("Đã chạy xong.", icon=":material/check_circle:")
    else:
        st.error(f"Chạy bị lỗi: {run.message}", icon=":material/error:")


def _switch(label: str, key: str, is_on: bool, apply: Callable[[bool], None], disabled: bool = False) -> None:
    """A toggle that always shows the stored state and changes it only when THIS user clicks: a job switched in
    another session is followed, never pushed back to what this screen showed before."""

    def clicked() -> None:
        try:
            apply(st.session_state[key])
        except AppError as exc:
            st.session_state[f"{key}.error"] = exc.message

    st.session_state[key] = is_on
    st.toggle(label, key=key, on_change=clicked, disabled=disabled)
    if (error := st.session_state.pop(f"{key}.error", None)) is not None:
        st.error(f"Chưa làm được: {error}", icon=":material/error:")


def _enabled_note() -> bool:
    settings = get_settings()
    if not settings.jobs_enabled:
        st.info(
            "Tác vụ tự động chỉ chạy trên máy chủ chính. Trên máy này chúng đang tắt nên chỉ xem được danh sách.",
            icon=":material/info:",
        )
    elif not settings.public_url:
        st.warning(
            "Chưa cài địa chỉ của ứng dụng trên máy chủ nên tác vụ tự động chưa gửi được email. "
            "Hãy báo người phụ trách khung sườn.",
            icon=":material/warning:",
        )
    return settings.jobs_enabled


# ---- sidebar: the user's own jobs ----
def _own_jobs(user: CurrentUser) -> list[Job]:
    return [job for job in discover_jobs() if JobStore.may_run_as(job, user)]


def has_own_jobs(user: CurrentUser | None) -> bool:
    """True where jobs run and at least one app lets this user schedule something for themselves."""
    return bool(user and get_settings().jobs_enabled and _own_jobs(user))


@st.dialog("Lịch tự động của tôi", icon=":material/schedule:")
def own_jobs_dialog() -> None:
    from backend.core.current_user import get_current_user

    user = get_current_user()
    if user is None:
        return
    store, titles, runner = JobStore(), _app_titles(), user.username.lower()
    st.caption("Bật việc nào thì ứng dụng tự làm việc đó đúng lịch, dưới tên bạn, kể cả khi bạn không mở ứng dụng.")
    if MailAccountManager().own() is None:
        st.warning(
            "Bạn chưa điền **Email của tôi**: việc nào cần gửi email dưới tên bạn sẽ báo lỗi.",
            icon=":material/mail:",
        )
    for job in _own_jobs(user):
        with st.container(border=True):
            st.markdown(f"**{job.title}**  \n:gray[{titles.get(job.feature_key, job.feature_key)}]")
            _switch(
                job.schedule.describe(),
                f"tc-own-job-{job.id}",
                store.switch_of(job, runner) is not None,
                lambda on, job=job: store.switch_own(job, on),
            )
            st.caption(f"Lần chạy gần nhất: {_result(store.last_run(job, runner))}")
            if st.button("Chạy ngay", key=f"tc-own-job-run-{job.id}", icon=":material/play_arrow:", type="tertiary"):
                _run_now(job, runner)


# ---- admin page: the jobs of each app ----
def render_jobs_tab(page: "BasePage") -> None:
    actor = page.current_user
    jobs = [job for job in discover_jobs() if actor is None or actor.can_open_feature(job.feature_key)]
    if not jobs:
        empty_state(
            "Chưa có ứng dụng nào có tác vụ tự động.",
            "Tác vụ xuất hiện ở đây khi một ứng dụng có việc chạy theo lịch (hằng ngày, hằng tuần, hằng tháng).",
            icon="⏰",
        )
        return
    enabled = _enabled_note()
    store, titles = JobStore(), _app_titles()
    for job in jobs:
        with st.container(border=True):
            st.markdown(
                f"**{job.title}**  \n:gray[{titles.get(job.feature_key, job.feature_key)} · {job.schedule.describe()}]"
            )
            if job.schedule.per_user:
                names = sorted(switch.runner for switch in store.switches_of(job))
                role = f" (cần vai trò {job.schedule.role})" if job.schedule.role else ""
                st.caption(
                    f"Mỗi người tự bật cho mình ở **Lịch tự động của tôi**{role}, việc chạy dưới tên người đó. "
                    + (f"Đang bật: {', '.join(names)}." if names else "Chưa ai bật.")
                )
                continue
            with st.container(horizontal=True, vertical_alignment="center"):
                _switch(
                    "Đang bật",
                    page.key(f"job.on.{job.id}"),
                    store.switch_of(job, APP_RUNNER) is not None,
                    lambda on, job=job: store.switch_app_job(job, on),
                    disabled=not enabled,
                )
                run_now = st.button(
                    "Chạy ngay", key=page.key(f"job.run.{job.id}"), icon=":material/play_arrow:", disabled=not enabled
                )
            st.caption(
                f"Chạy dưới tên ứng dụng (hộp thư của ứng dụng). Lần gần nhất: {_result(store.last_run(job, APP_RUNNER))}"
            )
            if run_now:
                _run_now(job, APP_RUNNER)
    section_title("Các lần chạy gần đây")
    by_id = {job.id: job for job in jobs}
    runs = sorted((r for r in store.runs.list_all() if r.job_id in by_id), key=lambda r: r.created_at, reverse=True)
    data_table(
        [
            {
                "Bắt đầu": _when(run.created_at),
                "Ứng dụng": titles.get(by_id[run.job_id].feature_key, by_id[run.job_id].feature_key),
                "Tác vụ": by_id[run.job_id].title,
                "Chạy dưới tên": run.runner or "Ứng dụng",
                "Kỳ": "Chạy tay" if run.slot == "manual" else run.slot,
                "Kết quả": {"ok": "Xong", "failed": "Lỗi"}.get(run.status.value, "Đang chạy"),
                "Thông báo": run.message,
            }
            for run in runs[:HISTORY_ROWS]
        ],
        empty_message="Chưa có lần chạy nào.",
        key=page.key("job.history"),
    )
