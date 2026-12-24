# Kế hoạch triển khai: Công việc phòng SO (`so_tasks`)

## 1. Tóm tắt
Ứng dụng 6 màn hình cho 5 người phòng SO: lập kế hoạch theo dự án, giao việc, theo dõi việc hằng ngày, dời ngày bằng
nút, việc định kỳ hằng tháng tự tạo, email nhắc việc 07:30, tổng quan và xuất Excel, đường dẫn tài liệu trong từng việc.
Nguồn duy nhất: `docs/business/so_tasks.md` (khối "Giao diện đã chốt" ở đầu mục 8).

## 2. Scaffold (đã chạy)
`new_feature.py so_tasks --title "Công việc phòng SO" --developer Xuan2894 --prefix soteam --icon "✅" --group "Phòng SO" --owner "Phòng SO"`
Nhánh: `vibe/soteam-so_tasks-2412` từ `origin/dev`.

## 3. Quyết định kỹ thuật chung
- Role: manifest `roles=(("QUAN_LY", "Sếp / Trưởng team"),)`. Manager = role QUAN_LY, or an administrator / master, or
  `current_user is None` (system code, tests). `RoleCode` StrEnum lives in models, re-exported by `dto/common_dto.py`.
- Who am I: `current_user.username` matched to `Member.username`, trimmed and case-insensitive.
- `today`: Việt Nam date. Services take `today: date | None = None` in `__init__` (tests inject); default = the Việt Nam
  clock provided by the framework's jobs module (offset setting), never the server's local zone.
- Every read depends on the current user or on today's date -> NO `@cached_query` on any method (comment why once in the
  controller). Tables are small (5 people); read with `find_by` where possible, load notes / history / links only for the
  opened task, and for `move_count` read the history once per call (never once per task).
- Bulk operations are all-or-nothing: check every task first, then `save_many`.
- BR-13 raises `ReasonRequiredError(BusinessRuleViolation)` with `code = "REASON_REQUIRED"`: the page recognises
  `exc.code`, opens the small window asking for the reason, and calls the same use case again with `reason`.
- Texts typed by users: on screen as plain text (escape markdown before any `st.markdown` / button label); a link button
  only for `http(s)://`; in mails as values (MailContent escapes them).

## 4. Controller contract (binding)
`backend/features/so_tasks/controllers/so_tasks_controller.py::SoTasksController`. Python enum values = the Vietnamese
labels of the document unless stated.

Common (`dto/common_dto.py`): `MessageResponse(message, count=0)`; `MemberOptionDTO(id, username, full_name)`;
`ProjectOptionDTO(id, name)`; `FormOptionsDTO(is_manager, is_member, my_member_id, my_name, members[active MemberOptionDTO],
projects[ProjectOptionDTO, status Đang làm, that this user may choose])`; enums `TaskCategory, TaskStatus, Priority,
ProjectStatus, MoveMode, DateKind, RoleCode`.
`TaskRowDTO`: id, title, description, category, project_id, project_name, assignee_id, assignee_name, created_by_name,
planned_date, due_date, status, waiting_for, priority, estimated_hours (float|None), completed_date, is_late, days_late,
plan_after_due, move_count, is_mine, can_edit_all (BR-08: every field), can_edit_plan (planned date / status),
can_cancel (BR-09).

| UC | Method | Request | Response |
|---|---|---|---|
| UC-01 | `list_my_tasks` | `ListMyTasksRequest(category?, status?, keyword="")` | `MyTasksResponse(options, notice="" (text when not a member), groups: list[TaskGroupDTO(code LATE/TODAY/WEEK/LATER/DONE, label, count, tasks)])`, always 5 groups in order |
| UC-02 | `add_task` | `AddTaskRequest(title, description="", category, project_id?, assignee_id? (None = me), planned_date, due_date, priority, estimated_hours?)` | `MessageResponse` |
| UC-03 | `update_task` | `UpdateTaskRequest(task_id, title, description, category, project_id?, assignee_id, planned_date, due_date, priority, estimated_hours?, reason="")`; only CHANGED fields need the right to edit | `MessageResponse` |
| UC-04 | `change_status` | `ChangeStatusRequest(task_ids, status, waiting_for="")` | `MessageResponse` |
| UC-05 | `move_tasks` | `MoveTasksRequest(mode: NEXT_DAY / PREVIOUS_DAY / NEXT_WEEK / PICK_DATE / EACH, task_ids=[], target_date?, items: list[TaskDateDTO(task_id, new_date)]=[], reason="")` | `MoveTasksResponse(message, moved, after_due, first_new_date?)` |
| UC-06 | `undo_last_move` | `EmptyRequest` | `MessageResponse` |
| UC-07 | `add_note` | `AddNoteRequest(task_id, content)` | `MessageResponse` |
| UC-08 | `get_task` | `GetTaskRequest(task_id)` | `TaskDetailResponse(options, task, can_add_link, notes[NoteDTO(author, written_at, content)], history[DateChangeDTO(changed_at, changed_by, kind, old_date, new_date, reason, is_undone)], links[LinkDTO(id, name, address, is_web, added_by, added_at, can_remove)])` |
| UC-09 | `get_week` | `GetWeekRequest(any_day? (None = today), category?, member_id?)` | `WeekResponse(options, notice, monday, friday, is_this_week, days[WeekDayDTO(date, label "Thứ 2".., holiday_name, is_today)], rows[WeekRowDTO(member_id, full_name, cells[WeekCellDTO(date, hours, overloaded, tasks)])], task_count)` |
| UC-10 | `get_projects` | `GetProjectsRequest(status?, project_id?)` | `ProjectsResponse(options, projects[ProjectRowDTO(id, name, description, start_date, end_date, status, task_count, late_count, progress_percent)], selected: ProjectRowDTO?, tasks[TaskRowDTO])`; unknown / not visible project_id -> selected None, no error |
| UC-11 | `save_project` | `SaveProjectRequest(project_id?, name, description, start_date, end_date, status)` | `SaveProjectResponse(message, project_id)` |
| UC-12 | `save_project_plan` | `SaveProjectPlanRequest(project_id, rows: list[PlanRowDTO(task_id?, title?, assignee_id?, planned_date?, due_date?, priority?, estimated_hours?)], reason="")`; a completely empty new row is ignored; rows of tasks already Hoàn thành / Hủy stay unchanged; row number = position in `rows`, from 1 | `MessageResponse` |
| UC-13 | `list_recurring` | `EmptyRequest` | `RecurringListResponse(options, items[RecurringRowDTO(id, title, description, assignee_id, assignee_name, due_day, next_due_date?, priority, estimated_hours, is_active)])` |
| UC-14 | `save_recurring` | `SaveRecurringRequest(recurring_id?, title, description, assignee_id, due_day, priority, estimated_hours?, is_active)` | `MessageResponse` (count = tasks created) |
| UC-15 | `create_due_recurring` | `EmptyRequest`; `@scheduled(at="06:00", title="Tạo việc định kỳ")` | `MessageResponse` |
| UC-16 | `get_overview` | `OverviewRequest(date_from?, date_to? (None = this month), member_id?, category?)` | `OverviewResponse(options, date_from, date_to, total, done, open, late, on_time_percent (float or None), by_category[CategoryCountDTO(category, count)], by_member_status[MemberStatusCountDTO(full_name, status, count)], members[MemberSummaryDTO(full_name, total, done, open, late, on_time_percent, ad_hoc, recurring, project, hours)] + last row "Cả team", late_tasks[TaskRowDTO])` |
| UC-17 | `export_overview` | `OverviewRequest` | `FileDownloadDTO` |
| UC-18 | `send_morning_mail` | `EmptyRequest`; `@scheduled(at="07:30", weekday=("mon","tue","wed","thu","fri"), title="Email nhắc việc buổi sáng")` | `MessageResponse` |
| UC-19 | `get_settings_view` | `EmptyRequest` | `SettingsResponse(members[MemberDTO(id, username, full_name, email, receives_reminder, receives_summary, sort_order, is_active)], holidays[HolidayDTO(id, date, name)])` |
| UC-20 | `save_members` | `SaveMembersRequest(rows: list[MemberInputDTO])` (fields optional; id None = new; a stored member absent from rows is unchanged) | `MessageResponse` |
| UC-21 | `save_holidays` | `SaveHolidaysRequest(rows: list[HolidayInputDTO])` (the full list: a stored day absent from rows is soft-deleted) | `MessageResponse` |
| UC-22 | `add_link` | `AddLinkRequest(task_id, name, address)` | `MessageResponse` |
| UC-23 | `remove_link` | `RemoveLinkRequest(link_id)` | `MessageResponse` |

Manager-only reads (UC-13, UC-16, UC-17, UC-19) raise the BR-04 error for a member. The user must be able to view a task
(BR-07) for UC-07, UC-08, UC-22. Mail to several people: one failure is logged and the others still go; if NO mail could
be sent because of errors, raise so that the run is shown as failed.

Pages (`frontend/features/so_tasks/pages/`), menu order:

| Page | File | Slug | Screen | menu_group |
|---|---|---|---|---|
| `MyTasksPage` | `my_tasks_page.py` | (landing) | 1 | Công việc |
| `WeekPage` | `week_page.py` | `lich-tuan` | 2 | Công việc |
| `ProjectPage` | `project_page.py` | `du-an` | 3 | Công việc |
| `RecurringPage` | `recurring_page.py` | `viec-dinh-ky` | 4 | Quản lý |
| `OverviewPage` | `overview_page.py` | `tong-quan` | 5 | Quản lý |
| `SettingsPage` | `settings_page.py` | `cai-dat` | 6 | Quản lý |

## 5. Các bước
- [x] Step 0 UI concept recorded
- [x] Scaffold
- [x] Backend (section 9) - ALL CHECKS PASSED
- [x] UI design (section 10)
- [x] UI build (section 11) - ALL CHECKS PASSED
- [x] Gateway registration check
- [x] Navigation check
- [x] Scaffold ping removed
- [x] Document updated
- [x] Verify (Step 5)
- [x] Report

## 6. Fix log
(symptom -> cause -> fix -> verification)
- Last row of a task table half hidden -> the sideways scrollbar covered it -> table height leaves room for the scrollbar -> seen in the browser at 1366 px.
- Year cut in the date columns, red warning cut -> automatic widths too narrow -> fixed widths -> seen in the browser.

## 7. Requirement Traceability Matrix
| Spec item | Description (VI) | Code element | Test | Status |
|---|---|---|---|---|
| 4.1 username | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 full_name | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 email | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 receives_reminder | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 receives_summary | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 sort_order | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.1 is_active | Thành viên (Member) | models/entities.py::Member | test_tasks, test_team | ✅ |
| 4.2 name | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.2 description | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.2 start_date | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.2 end_date | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.2 status | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.2 progress_percent | Dự án (Project) | models/entities.py::Project | test_tasks, test_team | ✅ |
| 4.3 title | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 description | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 category | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 project | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 recurring | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 period | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 assignee | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 created_by | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 planned_date | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 due_date | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 status | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 waiting_for | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 priority | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 estimated_hours | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 completed_date | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 is_late | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 plan_after_due | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.3 move_count | Công việc (Task) | models/entities.py::Task | test_tasks, test_team | ✅ |
| 4.4 task | Ghi chú (TaskNote) | models/entities.py::TaskNote | test_tasks, test_team | ✅ |
| 4.4 author | Ghi chú (TaskNote) | models/entities.py::TaskNote | test_tasks, test_team | ✅ |
| 4.4 written_at | Ghi chú (TaskNote) | models/entities.py::TaskNote | test_tasks, test_team | ✅ |
| 4.4 content | Ghi chú (TaskNote) | models/entities.py::TaskNote | test_tasks, test_team | ✅ |
| 4.5 task | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 kind | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 old_date | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 new_date | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 reason | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 changed_by | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 changed_at | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 batch | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.5 is_undone | Lịch sử đổi ngày (DateChange) | models/entities.py::DateChange | test_tasks, test_team | ✅ |
| 4.6 title | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 description | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 assignee | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 due_day | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 priority | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 estimated_hours | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.6 is_active | Việc định kỳ (RecurringTask) | models/entities.py::RecurringTask | test_tasks, test_team | ✅ |
| 4.7 date | Ngày nghỉ (Holiday) | models/entities.py::Holiday | test_tasks, test_team | ✅ |
| 4.7 name | Ngày nghỉ (Holiday) | models/entities.py::Holiday | test_tasks, test_team | ✅ |
| 4.8 task | Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng) | models/entities.py::TaskLink | test_tasks, test_team | ✅ |
| 4.8 name | Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng) | models/entities.py::TaskLink | test_tasks, test_team | ✅ |
| 4.8 address | Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng) | models/entities.py::TaskLink | test_tasks, test_team | ✅ |
| 4.8 added_by | Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng) | models/entities.py::TaskLink | test_tasks, test_team | ✅ |
| 4.8 added_at | Đường dẫn (TaskLink) (thêm 2026-12-24 theo yêu cầu người dùng) | models/entities.py::TaskLink | test_tasks, test_team | ✅ |
| 5 Cong viec | 14 cột | builders/overview_builders.py | test_overview_and_mail::test_ac29 | ✅ |
| 5 Tong hop | 10 cột | builders/overview_builders.py | test_overview_and_mail::test_ac29 | ✅ |
| UC-01 | Xem việc của tôi | list_my_tasks() -> services/list_my_tasks_service.py | test_tasks::test_ac01 test_ac02 | ✅ |
| UC-02 | Thêm việc | add_task() -> services/add_task_service.py | test_tasks::test_ac03 test_ac04 test_uc02 | ✅ |
| UC-03 | Sửa việc | update_task() -> services/update_task_service.py | test_tasks::test_ac07 test_ac08 test_uc03 | ✅ |
| UC-04 | Đổi trạng thái | change_status() -> services/change_status_service.py | test_tasks::test_ac09 test_ac10 test_uc04 | ✅ |
| UC-05 | Dời ngày kế hoạch | move_tasks() -> services/move_tasks_service.py | test_tasks::test_ac11..test_ac15 test_uc05 | ✅ |
| UC-06 | Hoàn tác lần dời gần nhất | undo_last_move() -> services/undo_last_move_service.py | test_tasks::test_ac16 test_br16 | ✅ |
| UC-07 | Thêm ghi chú | add_note() -> services/add_note_service.py | test_tasks::test_ac17 | ✅ |
| UC-08 | Xem chi tiết một việc | get_task() -> services/get_task_service.py | test_tasks::test_ac17 test_br07 | ✅ |
| UC-09 | Xem lịch tuần | get_week() -> services/get_week_service.py | test_team::test_ac18 test_ac19 | ✅ |
| UC-10 | Xem dự án | get_projects() -> services/get_projects_service.py | test_team::test_ac20 test_ac21 | ✅ |
| UC-11 | Thêm / sửa dự án | save_project() -> services/save_project_service.py | test_team::test_ac22 test_br18 | ✅ |
| UC-12 | Lập kế hoạch và phân bổ việc trong dự án | save_project_plan() -> services/save_project_plan_service.py | test_team::test_ac23 test_uc12 | ✅ |
| UC-13 | Xem việc định kỳ | list_recurring() -> services/list_recurring_service.py | test_team::test_ac24 | ✅ |
| UC-14 | Thêm / sửa việc định kỳ | save_recurring() -> services/save_recurring_service.py | test_team::test_ac24 test_uc14 | ✅ |
| UC-15 | Tạo việc định kỳ | create_due_recurring() -> services/create_due_recurring_service.py | test_team::test_ac25..test_ac27 test_br19 | ✅ |
| UC-16 | Xem tổng quan | get_overview() -> services/get_overview_service.py | test_overview_and_mail::test_ac28 test_br20 | ✅ |
| UC-17 | Xuất Excel | export_overview() -> services/export_overview_service.py | test_overview_and_mail::test_ac29 test_uc17 | ✅ |
| UC-18 | Gửi email buổi sáng | send_morning_mail() -> services/send_morning_mail_service.py | test_overview_and_mail::test_ac30..test_ac32 test_uc18 | ✅ |
| UC-19 | Xem cài đặt | get_settings_view() -> services/get_settings_view_service.py | test_team::test_ac34 test_ac35 | ✅ |
| UC-20 | Lưu thành viên | save_members() -> services/save_members_service.py | test_team::test_ac33 test_br26 | ✅ |
| UC-21 | Lưu ngày nghỉ | save_holidays() -> services/save_holidays_service.py | test_team::test_ac34 test_uc21 | ✅ |
| UC-22 | Thêm đường dẫn vào việc (thêm 2026-12-24) | add_link() -> services/add_link_service.py | test_team::test_ac36_ac37 test_br29 | ✅ |
| UC-23 | Gỡ đường dẫn (thêm 2026-12-24) | remove_link() -> services/remove_link_service.py | test_team::test_ac38 | ✅ |
| BR-01 | Tên việc bắt buộc, 3-200 ký tự (khai báo việc định kỳ: 3-180 ký tự) | business/task_rules.py::TitleRule | test_rules + AC tests | ✅ |
| BR-02 | Phân loại bắt buộc. Loại Dự án phải chọn dự án đang ở trạng thái Đang | business/task_rules.py::CategoryRule | test_rules + AC tests | ✅ |
| BR-03 | Thành viên chỉ thêm việc cho chính mình, và chỉ thêm vào dự án mình th | business/task_rules.py::AssignmentRule | test_rules + AC tests | ✅ |
| BR-04 | Chỉ Quản lý và Quản trị viên được: lập dự án, lập kế hoạch dự án, khai | business/access_business.py::ManagerRule | test_rules + AC tests | ✅ |
| BR-05 | Ngày làm việc là thứ 2 đến thứ 6 và không nằm trong danh sách ngày ngh | business/task_rules.py::WorkingDayRule | test_rules + AC tests | ✅ |
| BR-06 | Khi thêm việc, deadline phải bằng hoặc sau ngày kế hoạch | business/task_rules.py::DueAfterPlanRule | test_rules + AC tests | ✅ |
| BR-07 | Quyền xem: Quản lý xem mọi việc; Thành viên xem việc của mình và mọi v | business/access_business.py::ViewTaskRule | test_rules + AC tests | ✅ |
| BR-08 | Quyền sửa: Quản lý sửa mọi thông tin của mọi việc. Thành viên với việc | business/access_business.py::EditTaskRule | test_rules + AC tests | ✅ |
| BR-09 | Người làm tự chuyển sang Hoàn thành, không cần xác nhận. Chuyển sang H | business/access_business.py::CancelTaskRule | test_rules + AC tests | ✅ |
| BR-10 | Trễ hạn khi việc đang mở và deadline < hôm nay. Số ngày trễ = hôm nay | business/task_business.py::TaskBusiness | test_rules + AC tests | ✅ |
| BR-11 | Mỗi việc vào đúng một nhóm, xét lần lượt: Đã xong (Hoàn thành hoặc Hủy | business/task_business.py::TaskBusiness | test_rules + AC tests | ✅ |
| BR-12 | "Lùi 1 ngày" = ngày làm việc kế tiếp sau ngày kế hoạch. "Sớm 1 ngày" = | business/calendar_business.py::CalendarBusiness.step | test_rules + AC tests | ✅ |
| BR-13 | Dời ngày kế hoạch sang một ngày sau deadline thì vẫn cho, nhưng bắt bu | business/task_rules.py::ReasonRule | test_rules + AC tests | ✅ |
| BR-14 | Không dời ngày việc Hoàn thành hoặc Hủy | business/task_rules.py::MovableRule | test_rules + AC tests | ✅ |
| BR-15 | Mỗi lần ngày kế hoạch hoặc deadline thay đổi thì ghi một dòng lịch sử. | business/move_business.py::MoveBusiness | test_rules + AC tests | ✅ |
| BR-16 | Chỉ hoàn tác được lần dời gần nhất của chính mình trong hôm nay, và kh | business/move_business.py::UndoRule | test_rules + AC tests | ✅ |
| BR-17 | % hoàn thành dự án = số việc Hoàn thành / số việc không bị Hủy × 100, | business/project_business.py::ProjectBusiness | test_rules + AC tests | ✅ |
| BR-18 | Tên dự án bắt buộc, 3-200 ký tự, không trùng (không phân biệt hoa thườ | business/project_business.py::ProjectRule | test_rules + AC tests | ✅ |
| BR-19 | Việc định kỳ của tháng T: hạn gốc = ngày `due_day` của tháng T, tháng | business/recurring_business.py::RecurringBusiness | test_rules + AC tests | ✅ |
| BR-20 | Tổng quan tính trên các việc không bị Hủy có deadline trong khoảng đã | business/overview_business.py::OverviewBusiness | test_rules + AC tests | ✅ |
| BR-21 | Tỷ lệ đúng hạn = số việc Hoàn thành có ngày hoàn thành ≤ deadline / (s | business/overview_business.py::OverviewBusiness | test_rules + AC tests | ✅ |
| BR-22 | Số giờ dự kiến để trống, hoặc lớn hơn 0 và không quá 200 | business/task_rules.py::HoursRule | test_rules + AC tests | ✅ |
| BR-23 | Quá tải khi tổng số giờ dự kiến của các việc đang mở của một người tro | business/week_business.py::WeekBusiness | test_rules + AC tests | ✅ |
| BR-24 | Chỉ gửi email cho thành viên đang làm và có email. Nhắc việc theo `rec | business/mail_business.py::MailBusiness | test_rules + AC tests | ✅ |
| BR-25 | Tên đăng nhập bắt buộc và không trùng; họ tên bắt buộc; email nếu có p | business/settings_business.py::MemberRule | test_rules + AC tests | ✅ |
| BR-26 | Không xóa thành viên; chỉ chuyển sang không còn làm. Chỉ chuyển được k | business/settings_business.py::MemberLeaveRule | test_rules + AC tests | ✅ |
| BR-27 | Ngày nghỉ bắt buộc có ngày và tên, tên tối đa 100 ký tự, ngày không tr | business/settings_business.py::HolidayRule | test_rules + AC tests | ✅ |
| BR-28 | Đường dẫn: tên 1-100 ký tự; địa chỉ tối đa 2000 ký tự, bắt đầu bằng `h | business/link_business.py::LinkRule | test_rules + AC tests | ✅ |
| BR-29 | Thêm đường dẫn: người làm, người tạo việc, Quản lý. Gỡ: người đã thêm, | business/access_business.py::LinkAccessRule | test_rules + AC tests | ✅ |
| BR-01 | `business/<file>.py::<RuleClass>` | business/task_rules.py::TitleRule | test_rules + AC tests | ✅ |
| Screen 1 | Việc của tôi (landing page) | pages/my_tasks_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| Screen 2 | Lịch tuần | pages/week_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| Screen 3 | Dự án | pages/project_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| Screen 4 | Việc định kỳ (chỉ Quản lý) | pages/recurring_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| Screen 5 | Tổng quan (chỉ Quản lý) | pages/overview_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| Screen 6 | Cài đặt (chỉ Quản lý) | pages/settings_page.py | test_pages_render + chạy thử trên trình duyệt | ✅ |
| AC-01 | UC-01, BR-11 | theo UC / BR trong ngoặc | test_tasks::test_ac01 | ✅ |
| AC-02 | UC-01 | theo UC / BR trong ngoặc | test_tasks::test_ac02 | ✅ |
| AC-03 | UC-02, BR-03 | theo UC / BR trong ngoặc | test_tasks::test_ac03 | ✅ |
| AC-04 | UC-02, BR-06 | theo UC / BR trong ngoặc | test_tasks::test_ac04 | ✅ |
| AC-05 | UC-02, BR-02 | theo UC / BR trong ngoặc | test_tasks::test_ac05 | ✅ |
| AC-06 | UC-02, BR-05 | theo UC / BR trong ngoặc | test_tasks::test_ac06 | ✅ |
| AC-07 | UC-03, BR-08 | theo UC / BR trong ngoặc | test_tasks::test_ac07 | ✅ |
| AC-08 | UC-03, BR-08 | theo UC / BR trong ngoặc | test_tasks::test_ac08 | ✅ |
| AC-09 | UC-04, BR-09 | theo UC / BR trong ngoặc | test_tasks::test_ac09 | ✅ |
| AC-10 | UC-04, BR-09 | theo UC / BR trong ngoặc | test_tasks::test_ac10 | ✅ |
| AC-11 | UC-05, BR-12 | theo UC / BR trong ngoặc | test_tasks::test_ac11 | ✅ |
| AC-12 | UC-05, BR-12 | theo UC / BR trong ngoặc | test_tasks::test_ac12 | ✅ |
| AC-13 | UC-05, BR-13 | theo UC / BR trong ngoặc | test_tasks::test_ac13 | ✅ |
| AC-14 | UC-05, BR-15 | theo UC / BR trong ngoặc | test_tasks::test_ac14 | ✅ |
| AC-15 | UC-05, BR-14 | theo UC / BR trong ngoặc | test_tasks::test_ac15 | ✅ |
| AC-16 | UC-06, BR-16 | theo UC / BR trong ngoặc | test_tasks::test_ac16 | ✅ |
| AC-17 | UC-07, UC-08 | theo UC / BR trong ngoặc | test_tasks::test_ac17 | ✅ |
| AC-18 | UC-09, BR-07 | theo UC / BR trong ngoặc | test_team::test_ac18 | ✅ |
| AC-19 | UC-09, BR-23 | theo UC / BR trong ngoặc | test_team::test_ac19 | ✅ |
| AC-20 | UC-10, BR-07 | theo UC / BR trong ngoặc | test_team::test_ac20 | ✅ |
| AC-21 | UC-10, BR-17 | theo UC / BR trong ngoặc | test_team::test_ac21 | ✅ |
| AC-22 | UC-11, BR-18 | theo UC / BR trong ngoặc | test_team::test_ac22 | ✅ |
| AC-23 | UC-12 | theo UC / BR trong ngoặc | test_team::test_ac23 | ✅ |
| AC-24 | UC-13, UC-14, BR-19 | theo UC / BR trong ngoặc | test_team::test_ac24 | ✅ |
| AC-25 | UC-15, BR-19 | theo UC / BR trong ngoặc | test_team::test_ac25 | ✅ |
| AC-26 | UC-15, BR-19 | theo UC / BR trong ngoặc | test_team::test_ac26 | ✅ |
| AC-27 | UC-15, BR-19 | theo UC / BR trong ngoặc | test_team::test_ac27 | ✅ |
| AC-28 | UC-16, BR-21 | theo UC / BR trong ngoặc | test_overview_and_mail::test_ac28 | ✅ |
| AC-29 | UC-17 | theo UC / BR trong ngoặc | test_overview_and_mail::test_ac29 | ✅ |
| AC-30 | UC-18, BR-24 | theo UC / BR trong ngoặc | test_overview_and_mail::test_ac30 | ✅ |
| AC-31 | UC-18 | theo UC / BR trong ngoặc | test_overview_and_mail::test_ac31 | ✅ |
| AC-32 | UC-18 | theo UC / BR trong ngoặc | test_overview_and_mail::test_ac32 | ✅ |
| AC-33 | UC-20, BR-26 | theo UC / BR trong ngoặc | test_team::test_ac33 | ✅ |
| AC-34 | UC-19, UC-21, BR-27 | theo UC / BR trong ngoặc | test_team::test_ac34 | ✅ |
| AC-35 | BR-04 | theo UC / BR trong ngoặc | test_team::test_ac35 | ✅ |
| AC-36 | UC-22, BR-28 | theo UC / BR trong ngoặc | test_team::test_ac36 | ✅ |
| AC-37 | UC-22, BR-28 | theo UC / BR trong ngoặc | test_team::test_ac37 | ✅ |
| AC-38 | UC-23, BR-29 | theo UC / BR trong ngoặc | test_team::test_ac38 | ✅ |
