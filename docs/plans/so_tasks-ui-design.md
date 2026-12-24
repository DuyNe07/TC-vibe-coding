# UI design: so_tasks (Công việc phòng SO)

Sources: `docs/business/so_tasks.md` (section 8 and "Giao diện đã chốt"), `docs/plans/so_tasks-implementation-plan.md`
sections 3-4. Streamlit **1.64.0**: every signature below was checked against the installed version. Points marked
**[probed]** were also tried in a running throwaway app, in a browser at 1366 px width with the TC theme.

The backend is built in parallel: before coding, read the real `backend/features/so_tasks/dto/*.py` and correct any
module or field name that differs. Vietnamese labels stay exactly as written here.

## 0. Shared conventions

### 0.1 Files
```
frontend/features/so_tasks/
├── manifest.py
├── pages/       my_tasks_page.py week_page.py project_page.py recurring_page.py overview_page.py settings_page.py
└── components/
    ├── display.py          labels, colours, formats, escaping, member labels, today
    ├── feedback.py         flash, nonce, guarded call
    ├── dialog_state.py     open_dialog(...) / take_dialog(...)
    ├── task_table.py       task table: red rows, ticks, name opens the detail window
    ├── task_actions.py     action bar (move, undo, status) - Screens 1, 2, 3
    ├── task_dialogs.py     add, detail, reason, confirm cancel + render_task_dialog(...)
    ├── task_detail_tabs.py bodies of the 4 tabs of the detail window
    ├── week_grid.py        Screen 2 grid
    ├── edit_buffer.py      frozen rows of the add/delete tables (Screens 3, 6) and the merge at save time
    ├── project_blocks.py   project dialog + plan editor
    └── recurring_dialog.py
```
Components are plain functions taking `page: BasePage` (for `page.key`, `page.state`) and `feature` (the opened
controller). Delete the scaffold's `main_page.py`. Manifest: `pages` = the 6 pages in menu order,
`roles=(("QUAN_LY", "Sếp / Trưởng team"),)`; title, icon, group, owner as scaffolded.

### 0.2 `display.py`
| Function / constant | Meaning |
|---|---|
| `today_vn() -> date` | `local_now().date()` from `backend.core.jobs.schedule` (Việt Nam clock, never the server zone) |
| `date_text(d)` | `DD/MM/YYYY`, `"-"` when None; `day_month(d)` -> `DD/MM` |
| `datetime_text(dt)` | aware value converted to `local_now().tzinfo`, then `DD/MM/YYYY HH:mm` (`format_datetime` uses the server zone: do not use it) |
| `hours_text(h)` | `2,5`, `9` (no useless zeros), `""` when None |
| `percent_text(p)` | `60,0%`, `"-"` when None (BR-21) |
| `md_escape(text)` | backslash before ``\ ` * _ { } [ ] ( ) # + - . ! | ~ > < $ :`` and newlines -> space. **Every** user text inside `st.markdown`, `st.badge`, a button / checkbox label, `panel(title)` or `section_title` goes through it. Not needed in table cells, `st.text`, `st.code`, input values or select options |
| `member_labels(members) -> dict[id, label]` | label = full name; when two members share a name: `Nguyễn Văn A (nguyenvana)` for each of them |
| `CATEGORY_COLORS` | Phát sinh `orange`, Định kỳ `blue`, Dự án `violet` |
| `STATUS_COLORS` | Chưa làm `gray`, Đang làm `blue`, Chờ người khác `orange`, Hoàn thành `green`, Hủy `gray` |
| `PRIORITY_COLORS` | Cao `red`, Trung bình `gray`, Thấp `gray` |
| `is_red(task)` | `task.is_late or task.plan_after_due` |
| `warning_text(task)` | `Trễ 3 ngày`, `Kế hoạch sau deadline`, both joined by `; `, or `""` (never colour alone) |

Enum members: their values are the Vietnamese labels, so `format_func=lambda v: v.value`; use `.value` in table cells.
"Tất cả": in `selectbox` it is the option `None` (`format_func` -> `"Tất cả"`). In `segmented_control` None means "nothing
picked", so use the string option `"Tất cả"` with `default="Tất cả", required=True` and send None to the backend for it.

### 0.3 Messages, nonce, errors (`feedback.py`)
```python
def set_flash(state, message): ...        # state.set("flash", message)
def show_flash(state): ...                # FIRST line of every render(): st.toast(md_escape(msg), icon=":material/check:", duration="long")
def nonce(page) -> int                    # state "nonce.<PageClass>", default 0
def bump(page) -> None                    # +1: ticks, "Dời đến ngày", new status and editors all restart empty
def guarded(call) -> result | None        # AppError -> show_error; PydanticValidationError -> show_error(InvalidInputError.from_pydantic)
def needs_reason(exc) -> bool             # exc.code == "REASON_REQUIRED"
```
- **Success on the page**: `set_flash(result.message)` -> `bump(page)` -> `st.rerun()`. The message is shown by the next run.
- **Failure on the page**: `show_error(exc)` under the buttons, no bump, no rerun: ticks and typed values stay.
- **Inside a window**: BasePage's error boundary does NOT cover it (a window reruns alone). Every call in a window goes
  through `guarded` or its own `try`. Success that keeps the window open: `st.success` inside the window, never a toast
  (**[probed]**: the toast covers the window's X button). Success that closes it: `set_flash` + `bump` + `st.rerun()`.
- `get_current_user()` already works in windows (framework session source); nothing to restore.
- Never write `st.session_state[<widget key>]` after the widget was drawn. Clearing is done only by the nonce in the key.

### 0.4 Selection never leaks
| Place | Widget key |
|---|---|
| Task tables | `page.key(f"{name}.{nonce}.{crc}")`, `crc = zlib.crc32("|".join(task ids in row order))` |
| Week checkboxes | `page.key(f"pick.{nonce}.{monday:%Y%m%d}.{category}.{member_id}.{task.id}")` |

The crc is required: Streamlit keeps ticks by row POSITION for a keyed table, so without it a filter change, or a task
added by someone else, would leave the tick on a different task. Any change of rows or order gives a new, unticked table.
Widgets that are not drawn lose their state, so going to another week and back also starts unticked.

### 0.5 Windows (`dialog_state.py`, `task_dialogs.py`)
Streamlit: one window per run, no nesting. So there is ONE pending request in the session and ONE place that opens it:
```python
open_dialog(page, kind, **data)  # state.set("dialog.<PageClass>", {"kind": kind, **data}) + opening counter +1
render_task_dialog(
    page, feature, options
)  # LAST line of render() on Screens 1, 2, 3, 5: pop the request, open that window
```
- The request is **popped before** the window function is called: the window then lives by its own reruns, and closing it
  never reopens it. Opening may come from an `on_click` callback or from a button branch of the same run.
- Kinds: `add`, `detail(task_id)`, `reason(request)`, `cancel(task_ids, titles)`; Screen 3 adds `project(project | None)`,
  Screen 4 `recurring(item | None)`.
- A window never opens another window. The detail window shows its reason field and its cancel confirmation inline.
- Widget keys in a window contain the opening counter: `page.key(f"dlg{n}.title")`, so each opening starts from fresh data.
- Because one window at most is requested per run, setting a second request simply replaces the first.

### 0.6 `task_table(page, feature, tasks, *, name, columns, selectable) -> list[TaskRowDTO]`
**Lead decision (binding): tables are shown ONLY through the shared `data_table`, never `st.dataframe` (supreme rule 4).**
- Rows: list of dicts keyed by Vietnamese label. Empty texts are `""`, never None.
- Red text: the column "Cảnh báo" = `st.column_config.MultiselectColumn("Cảnh báo", options=[...], color="red")` whose cells
  are lists (`["Trễ 3 ngày"]`, `["Trễ 3 ngày", "Sau deadline"]`, `[]`): red chips next to the name. Check the installed
  signature and that list cells survive `data_table(selection=...)`; if they do not, use a text cell `🔴 Trễ 3 ngày`.
- "Tên việc" = `st.column_config.ButtonColumn("Tên việc", type="tertiary", alignment="left", width="large", pinned=True,
  key=<table key + ".open">, on_click=<callback>)`. The callback reads `st.session_state[<that key>].row`, takes
  `ids[row]` (the ids of this table, passed as `args`) and calls `open_dialog("detail", task_id=...)`. **[probed]**: the
  name is shown literally (no markdown), a click opens the window and existing ticks stay.
- `data_table(rows, selection="multi", key=..., column_config=..., column_order=...)`; rows carry a hidden `id` (not in
  `column_order`) so ticked rows map back to tasks by id. Not selectable: no `selection`.

| Column | Config |
|---|---|
| Tên việc | ButtonColumn above |
| Cảnh báo | red chips (see above); left out when no row has one |
| Phân loại, Dự án, Người làm, Trạng thái, Ưu tiên, Đang chờ | `TextColumn` |
| Ngày kế hoạch, Deadline | `DateColumn(format="DD/MM/YYYY")` |
| Số giờ dự kiến | `NumberColumn(format="localized")` (value `float` or None) |
| Số lần dời, Số ngày trễ | `NumberColumn(format="%d")` |

### 0.7 Action bar: `task_actions(page, feature, selected, *, blocked="")`
One component for Screens 1, 2, 3. It is displayed ABOVE the table but needs the ticks, so the page reserves the place:
```python
bar = st.container(border=True)
selected = ...draw tables / grid...
with bar:
    task_actions(self, feature, selected)
```
```
Đã chọn 2 việc                                    (0: "Tick vào ô đầu dòng để chọn việc cần dời ngày hoặc đổi trạng thái.")
[→ Lùi 1 ngày] [← Sớm 1 ngày] [Sang tuần sau]  Dời đến ngày [dd/mm/yyyy] [Dời]   [↶ Hoàn tác]
Trạng thái mới [Đang làm v]  Đang chờ ai, chờ gì [__________]  [Đổi trạng thái]
```
Two rows `st.container(horizontal=True, vertical_alignment="bottom", gap="small")`. **[probed]** each fits one line.

| Element | Call | Action |
|---|---|---|
| Lùi 1 ngày | `st.button(icon=":material/arrow_forward:", help="Sang ngày làm việc kế tiếp")` | `move_tasks(mode=NEXT_DAY, task_ids)` |
| Sớm 1 ngày | `st.button(icon=":material/arrow_back:", help="Về ngày làm việc liền trước")` | `mode=PREVIOUS_DAY` |
| Sang tuần sau | `st.button(icon=":material/next_week:")` | `mode=NEXT_WEEK` |
| Dời đến ngày | `st.date_input(value=None, format="DD/MM/YYYY", width=150)` | - |
| Dời | `st.button(disabled=<no date>, help="Hãy chọn ngày trước")` | `mode=PICK_DATE, target_date` |
| Hoàn tác | `st.button(icon=":material/undo:", help="Trả lại ngày cũ của lần dời gần nhất hôm nay")`; needs no tick | `undo_last_move(EmptyRequest())` |
| Trạng thái mới | `st.selectbox(TaskStatus, index=None, placeholder="Chọn trạng thái", width=200)` | - |
| Đang chờ ai, chờ gì | `st.text_input(max_chars=200, width=300)`, drawn only for Chờ người khác | - |
| Đổi trạng thái | `st.button(disabled=<no status>)` | `change_status(task_ids, status, waiting_for)` |

- All keys carry the nonce. No tick: the buttons stay clickable and the backend answers "Hãy chọn ít nhất một việc."
- Success -> 0.3 (backend message, e.g. "Đã dời 3 việc. Có 1 việc nằm sau deadline.").
- `REASON_REQUIRED` -> `open_dialog("reason", request=<the same MoveTasksRequest>)`; the window opens in this same run.
- Status Hủy with at least one tick -> `open_dialog("cancel", ...)`; with no tick call the backend for its message.
  Hủy is always offered; a user without the right gets the BR-09 message.
- `blocked="<text>"`: every button disabled and the text shown as `st.caption` (Screen 3, unsaved plan).

### 0.8 Window "Thêm việc" (`st.dialog("Thêm việc", width="large", icon=":material/add_task:")`)
Plain widgets, not `st.form` (Dự án appears according to Phân loại).

| Field | Widget | Default |
|---|---|---|
| Tên việc | `text_input(max_chars=200)` | empty |
| Phân loại | `segmented_control([Phát sinh, Dự án], required=True)` | Phát sinh |
| Dự án | `selectbox(options.projects, index=None, placeholder="Chọn dự án")`, only when Dự án | none |
| Người làm | managers: `selectbox(member ids, format_func=labels)`; members: same widget disabled with their own name | `my_member_id` (a manager outside the list: none, must choose) |
| Ngày kế hoạch | `date_input(format="DD/MM/YYYY")` | today, or the next working day (see G1) |
| Deadline | `date_input(value=None, format="DD/MM/YYYY")` | empty |
| Ưu tiên | `segmented_control(Priority, required=True)` | Trung bình |
| Số giờ dự kiến | `number_input(value=None, min_value=0.0, step=0.5, format="%.2f", placeholder="Có thể để trống")` | empty |
| Mô tả | `text_area(max_chars=2000)` | empty |

Button "Lưu" (primary). A missing date: `st.warning("Hãy chọn ngày kế hoạch và deadline.")`, no call. Otherwise
`add_task(...)`; `assignee_id=None` for a member. Error: shown above the button, everything typed stays. Success: closes,
toast "Đã thêm việc.".

### 0.9 Window "Chi tiết việc" (`st.dialog("Chi tiết việc", width="large", icon=":material/task:", on_dismiss="rerun")`)
`on_dismiss="rerun"` refreshes the page behind after notes, links or status were changed. Each run of the window calls
`get_task(GetTaskRequest(task_id))` through `guarded`; an error (BR-07) is shown in the window and nothing else is drawn.

Head: `#### <tên việc>` (escaped), then a horizontal row of `st.badge`: phân loại, trạng thái, ưu tiên, red `Trễ N ngày`,
red `Kế hoạch sau deadline`. Caption: `Người tạo: … · Số lần dời ngày: … · Ngày hoàn thành: … · Đang chờ: …` (empty parts left out).
Then `st.tabs(["Thông tin", "Đường dẫn", "Ghi chú", "Lịch sử đổi ngày"])`: fixed labels without counts, so the open tab
stays open after each action **[probed]**.

**Tab Thông tin**
1. Status, when `can_edit_plan`: `selectbox("Trạng thái", TaskStatus)` = current, `text_input("Đang chờ ai, chờ gì")` when
   Chờ người khác (default `waiting_for`), button "Đổi trạng thái" -> `change_status([id], ...)` -> closes, toast.
   Hủy: first click only sets a window flag; the window then shows `st.warning("Hủy việc này? Việc sẽ không còn trong danh sách cần làm.")`
   with "Hủy việc" (primary) and "Không". Hủy is left out of the options when `can_cancel` is false, unless it is the current status.
2. Fields as in 0.8 with the task's values.

| Field | Enabled when |
|---|---|
| Tên việc, Mô tả, Deadline, Ưu tiên, Số giờ dự kiến | `can_edit_all` |
| Phân loại | `can_edit_all` and category is not Định kỳ (Định kỳ: disabled, single option) |
| Dự án | `can_edit_all` and Phân loại = Dự án |
| Người làm | `can_edit_all and options.is_manager` |
| Ngày kế hoạch | `can_edit_plan` |

   The current person / project is added to the options when it is not among them (no longer working, project closed).
   `can_edit_plan` only: caption "Việc được giao: bạn đổi được ngày kế hoạch và trạng thái. Thông tin khác hãy nhờ sếp hoặc trưởng team."
   Neither: caption "Bạn chỉ xem được việc này." and no "Lưu" button.
3. "Lưu" (primary) -> `update_task(all fields, reason=...)`. Disabled fields send the stored value. `REASON_REQUIRED` ->
   set the window flag `reason_needed`, `st.rerun(scope="fragment")`: the message and `text_area("Lý do", max_chars=500)` appear
   directly above "Lưu"; the typed values stay; the next "Lưu" sends the reason. Success: closes, toast "Đã lưu thay đổi.".

**Tab Đường dẫn** - empty: "Chưa có đường dẫn nào."
- Per link one bordered container: `is_web` -> `st.link_button(md_escape(name), address, icon=":material/open_in_new:")`;
  otherwise `st.text(name)` + `st.code(address, language=None, wrap_lines=True)` (has a copy icon) + caption
  "Chép đường dẫn rồi mở trong cửa sổ thư mục trên máy." Caption `<added_by> · <added_at>`.
- "Gỡ" `st.button(disabled=not can_remove, help="Chỉ người đã thêm, sếp hoặc trưởng team gỡ được")` -> `remove_link` ->
  fragment rerun, `st.success`. No confirmation (the UI concept asks again only for Hủy).
- `can_add_link`: `text_input("Tên gợi nhớ", max_chars=100)`, `text_input("Địa chỉ", max_chars=2000, placeholder="https://... hoặc D:\\...")`,
  button "Thêm đường dẫn" -> `add_link` -> inputs emptied by a window counter in their keys, fragment rerun.

**Tab Ghi chú**: `text_area("Ghi chú mới", max_chars=2000)` + "Gửi ghi chú" -> `add_note` -> emptied the same way, fragment
rerun. List newest first: bordered container, caption `<author> · <written_at>`, `st.text(content)` (keeps line breaks).
Empty: "Chưa có ghi chú nào."

**Tab Lịch sử đổi ngày**: `data_table`, columns Lúc đổi (text from `datetime_text`), Người đổi, Loại ngày, Ngày cũ, Ngày mới
(`DateColumn`), Lý do, Đã hoàn tác (`Có` / empty). Backend order kept. Empty: "Chưa đổi ngày lần nào."

### 0.10 Windows "Lý do" and "Hủy việc"
- `st.dialog("Ngày mới nằm sau deadline")`: the backend message, `text_area("Lý do", max_chars=500)`, "Dời ngày" (primary) ->
  `move_tasks(request.model_copy(update={"reason": reason}))`, "Đóng" -> `st.rerun()`. A reason that is too short: the
  same message in the window. Success: closes, toast, ticks cleared. Closing without saving keeps the ticks.
- `st.dialog("Hủy việc")`: "Hủy N việc dưới đây?", the names with `st.text` (first 10, then "và N việc khác"),
  "Hủy việc" (primary) -> `change_status(status=Hủy)`, "Không". Errors shown in the window.

### 0.11 Editable tables with new rows (`edit_buffer.py`) - Screens 3 and 6
In 1.64 a table that allows new rows **forgets everything typed as soon as its data OR its column options change**, even
with the same key. A colleague saving meanwhile would wipe the user's typing. Therefore:
1. Keep in the session the rows and options given to the table (the "buffer"). Reuse it while the user has unsaved edits,
   i.e. `st.session_state.get(key)` has a non-empty `edited_rows`, `added_rows` or `deleted_rows`; otherwise replace it by the data
   of this run. Token = nonce + project id.
2. On save, per stored row and cell: the cell differs from the buffer -> send the edited value; else -> send the value of
   this run's data. Nothing a colleague changed is overwritten by an old, untouched cell.
3. Existing rows are matched by the hidden `id` column (in the rows, not in `column_order`), new rows have `id = None`.
4. **Never `required=True` on these columns**: Streamlit silently withholds such incomplete new rows, so "Dòng 2: ..."
   (AC-23) could never appear.
5. New rows holding only column defaults (no typed text) are sent as a completely empty row so numbering is kept;
   trailing ones are dropped.
6. `is_dirty(key)` = rule 1's test; drives "Có thay đổi chưa lưu." and the "Bỏ thay đổi" button (`bump` + rerun).

People columns: `SelectboxColumn(options=[member ids], format_func=labels.get)`. **[probed]** the cell shows the name and
returns the id, so no name -> id mapping is needed and equal names are safe. Someone in the rows who is not in
`options.members` is added to the options. Dates come back as `date`, empty cells as `None`, numbers as `float`
(`int(...)` for Thứ tự). Empty number cells show a grey "None" in the shared `editable_table`: accepted.

## 1. Screen 1 - Việc của tôi
`MyTasksPage`, landing, icon ✅, `menu_group="Công việc"`, description "Việc hôm nay, việc trễ hạn và việc sắp tới của bạn."
```
[+ Thêm việc]
┌ Bộ lọc ── Phân loại (Tất cả|Phát sinh|Định kỳ|Dự án)   Trạng thái [v]   Từ khóa [____] ┐
[Trễ hạn 1] [Hôm nay 3] [Tuần này 2] [Sắp tới 4]
┌ action bar 0.7 ┐
( ) Sửa ngày trong bảng
Trễ hạn (1)   [table]      Hôm nay (3) [table]      Tuần này (2) [table]      Sắp tới (4) [table]
> Đã xong (5)
```
1. `show_flash`. Filters in `panel("Bộ lọc", icon="🔎")`, 3 columns, all `persist_state="session"`: Phân loại
   `segmented_control` (default Tất cả, see 0.2), Trạng thái `selectbox([None, *TaskStatus])`, Từ khóa `text_input`.
2. `data = feature.list_my_tasks(ListMyTasksRequest(...))` (safe on first load).
3. "Thêm việc" (primary, `:material/add:`, in a container reserved at the top), when `is_member or is_manager` -> window 0.8.
4. `data.notice` not empty: `st.info(notice)`, no tiles, bar or tables. Never `st.error`. Still finish with `render_task_dialog`.
5. `stat_row`: Trễ hạn, Hôm nay, Tuần này, Sắp tới from the groups' `count`.
6. No task in any group: `empty_state("Chưa có việc nào.")`, hint "Bấm Thêm việc để bắt đầu." when no filter is set, else
   "Hãy thử bỏ bớt bộ lọc." The action bar is still drawn (Hoàn tác).
7. Toggle "Sửa ngày trong bảng" `st.toggle`, default off.
   - **Off**: one selectable `task_table` per non-empty group under `section_title("<label> (<count>)")`; `selected` = all ticks.
     Đã xong in `st.expander("Đã xong (N)", key=, on_change="rerun")`, drawn only when `.open`.
     Columns: Tên việc, Cảnh báo, Phân loại, Dự án, Ngày kế hoạch, Deadline, Trạng thái, Ưu tiên, Số giờ dự kiến, Đang chờ, Số lần dời.
   - **On**: one `editable_table` with the open tasks where `can_edit_plan`: Nhóm, Tên việc, Deadline, Ngày kế hoạch,
     Trạng thái; everything disabled except Ngày kế hoạch = `DateColumn(format="DD/MM/YYYY", required=True)` (fixed rows, so
     `required` is right here). Key = nonce + crc of the ids. "Lưu" (primary) -> `move_tasks(mode=EACH, items=<changed rows>)`;
     nothing changed: `st.info("Chưa đổi ngày nào.")`. `REASON_REQUIRED` -> page flag, "Lý do" `text_area` directly above "Lưu"
     (typed dates stay), next "Lưu" sends it. The flag is cleared on success or when the toggle goes off.
     Action bar gets `selected=[]`, `blocked="Đang sửa ngày trong bảng. Tắt công tắc để tick chọn việc."`; Hoàn tác stays usable.
8. `render_task_dialog`.

## 2. Screen 2 - Lịch tuần
`WeekPage`, slug `lich-tuan`, icon 📅, group "Công việc", description "Ai làm gì ngày nào, ai quá tải, ai còn trống."
```
[+ Thêm việc]  [‹ Tuần trước] [Tuần này] [Tuần sau ›]   21/12/2026 - 25/12/2026
Bộ lọc: Phân loại (…)   Người làm [Tất cả v] (chỉ Quản lý)
┌ action bar ┐
┌──────────┬ Thứ 2 21/12 ┬ Thứ 3 22/12 ┬ Thứ 4 23/12 ┬ Thứ 5 24/12 ┬ Thứ 6 25/12 ┐
│          │             │             │             │  [Hôm nay]  │ [Noel]      │
├──────────┼─────────────┼─────────────┼─────────────┼─────────────┼─────────────┤
│Nguyễn    │9 giờ [Quá tải]            │             │             │             │
│Văn A     │┌☐ [Định kỳ]┐│             │             │             │             │
│          ││Tên việc    ││             │             │             │             │
│          ││Đang làm·28/12             │             │             │             │
```
1. Week: state `week.any_day` (None = this week). Buttons with `on_click`: `monday - 7 days`, `None`, `monday + 7 days`;
   "Tuần này" is disabled when `is_this_week`.
2. Phân loại as on Screen 1. **Người làm** needs the member list from the response, so its value is kept in the plain state
   `week.member_id`: the request reads the state; the selectbox (managers only) is drawn afterwards in the reserved place, `index`
   from the state, and its `on_change` copies the choice to the state. An id no longer in the list: reset to None and `st.rerun()`.
3. `get_week(GetWeekRequest(any_day, category, member_id))`. `notice` not empty: `st.info`; no rows then -> no grid.
4. `task_count == 0`: `empty_state("Tuần này chưa có việc nào.")`; the grid is still drawn when there are rows (shows who is free).
5. Grid (`week_grid.py`), `WIDTHS = [0.9, 2, 2, 2, 2, 2]`, `st.columns(WIDTHS, gap="xsmall")`. The header row and each person are a
   `st.container(border=True)` so the columns line up **[probed: readable at 1366 px with the menu open]**.
   - Header: `**Thứ 2** · 21/12`; today `:primary-badge[Hôm nay]`; holiday `:gray-badge[<tên ngày nghỉ>]`.
   - Cell top: hours > 0 -> `9 giờ`, when `overloaded` followed by `:red-badge[Quá tải]` (use `st.markdown`; a caption fades the red).
   - Task = `st.container(border=True, gap="xxsmall")` with exactly 3 elements:
     1. `st.checkbox(":blue-badge[Định kỳ]")` - the coloured badge IS the label;
     2. `st.button(title, type="tertiary", wrap=True, width="stretch")` -> detail window; label `:red[...]` when `is_red`;
     3. `st.markdown(":small[Đang làm · 28/12]")`, date red when `is_red`, plus the warning text when there is one.
     Do not put checkbox and name side by side: **[probed]** long names are cut.
   - `selected` = tasks whose checkbox is on. Tasks the user may not change are ticked freely; the backend answers.
6. Action bar, "Thêm việc", `render_task_dialog` as on Screen 1.

## 3. Screen 3 - Dự án
`ProjectPage`, slug `du-an`, icon 📁, group "Công việc", description "Lập kế hoạch dự án, phân bổ việc và theo dõi tiến độ."
```
Trạng thái dự án (Tất cả|Đang làm|Hoàn thành|Hủy)                         [+ Thêm dự án]
┌ Danh sách dự án (chọn một dòng) ┐
┌ <Tên dự án> [Đang làm]   mô tả   ▓▓▓▓░ 60%   [Sửa dự án] ┐
│ Kế hoạch | Dời ngày, đổi trạng thái                      │
```
1. Filter `segmented_control`, default Đang làm, `persist_state="session"`. State `project.id` = open project.
2. `get_projects(GetProjectsRequest(status, project_id=<state>))`, safe with None or an unknown id.
3. List: `data_table(selection="single")`, key with nonce + crc of ids; columns Tên, Ngày bắt đầu, Ngày kết thúc
   (`DateColumn`), Trạng thái, Số việc, Trễ hạn (`%d`), % hoàn thành `ProgressColumn(format="%d%%", min_value=0, max_value=100)`; `id` in the
   rows but not in `column_order`. Empty: "Chưa có dự án nào." A ticked id different from the state -> store it, `st.rerun()`.
   Unticking does not close the project (a refreshed list also unticks); its name is always the title of the block below.
4. "Thêm dự án" / "Sửa dự án" (managers only) -> `st.dialog("Dự án", width="large")`: Tên dự án (`max_chars=200`), Mô tả
   (`max_chars=2000`), Ngày bắt đầu (today), Ngày kết thúc (empty; missing -> `st.warning("Hãy chọn ngày bắt đầu và ngày kết thúc.")`),
   Trạng thái (new: Đang làm). "Lưu" -> `save_project` -> state `project.id = result.project_id`, closes, toast "Đã lưu dự án.".
5. `selected` None: caption "Chọn một dự án trong bảng để xem kế hoạch."
   Otherwise a panel: name, status badge, dates, description (`st.text`), `st.progress(percent / 100, text="Hoàn thành 60%")`, then:
   - **Manager**: `st.tabs(["Kế hoạch", "Dời ngày, đổi trạng thái"])`, NOT lazy, both always drawn, so typing in the first tab
     survives a look at the second.
     - *Kế hoạch*: `editable_table(allow_add_delete=True)` through 0.11. Columns: Dòng (disabled number, existing rows 1..n),
       Tên việc `TextColumn(max_chars=200)`, Người làm (0.11), Ngày kế hoạch, Deadline `DateColumn`, Trạng thái (disabled),
       Ưu tiên `SelectboxColumn`, Số giờ dự kiến `NumberColumn(format="localized")`. No column defaults.
       Caption: "Gõ thêm dòng ở cuối bảng, dòng mới được đánh số tiếp theo. Việc đã Hoàn thành hoặc Hủy không đổi khi lưu.
       Muốn bỏ một việc đã lưu, đổi trạng thái việc đó sang Hủy."
       "Lưu kế hoạch" (primary) -> `save_project_plan`. Rows sent = all existing rows in their "Dòng" order (a row removed
       in the table is sent with its stored values, so nothing is lost and numbers stay right), then the new rows.
       Errors "Dòng 2: ..." are shown under the button, one per line, table untouched. `REASON_REQUIRED` -> "Lý do" field
       above the button as on Screen 1. "Bỏ thay đổi" when dirty.
     - *Dời ngày, đổi trạng thái*: action bar + selectable `task_table` (Tên việc, Cảnh báo, Người làm, Ngày kế hoạch, Deadline,
       Trạng thái, Ưu tiên, Số giờ dự kiến). While the plan is dirty: `blocked="Kế hoạch có thay đổi chưa lưu. Hãy bấm Lưu kế hoạch
       hoặc Bỏ thay đổi trước."` and the name button does nothing but show that text.
   - **Member**: no tabs; action bar + the same table (all tasks of the project). Ticking someone else's task gets the BR-08 message.
     Caption "Bạn dời ngày và đổi trạng thái được việc của mình."
   - No task: manager sees the empty editor; member sees "Chưa có việc nào."
6. `render_task_dialog` (also opens `project`).

## 4. Screen 4 - Việc định kỳ
`RecurringPage`, slug `viec-dinh-ky`, icon 🔁, group "Quản lý", description "Khai báo một lần, mỗi tháng tự có việc."
1. `list_recurring(EmptyRequest())`. A member: the BR-04 message is shown by BasePage; nothing to handle.
2. Buttons: "Thêm việc định kỳ" (primary) -> window; "Tạo việc đến hạn ngay" -> `create_due_recurring` -> toast with the backend message.
3. `data_table`, columns: Sửa `ButtonColumn(type="tertiary")` with cell text "Sửa" (one click on the row opens its window),
   Tên việc, Người làm, Ngày hạn hằng tháng (`%d`), Hạn kế tiếp (text, `-` when None), Ưu tiên, Số giờ dự kiến (`hours_text`), Còn áp dụng
   `CheckboxColumn`. Empty: "Chưa có việc định kỳ nào. Hãy thêm việc đầu tiên."
4. `st.dialog("Việc định kỳ", width="large")`: Tên việc (`max_chars=180`), Người làm (`selectbox`, `index=None` when new; missing ->
   `st.warning("Hãy chọn người làm.")`), Ngày hạn hằng tháng `number_input(min_value=1, max_value=31, value=1, step=1)`, Ưu tiên, Số giờ dự
   kiến, Mô tả, Còn áp dụng `st.toggle` (on). Caption "Thay đổi chỉ áp dụng cho việc sinh ra sau này." "Lưu" -> `save_recurring` -> closes, toast.

## 5. Screen 5 - Tổng quan
`OverviewPage`, slug `tong-quan`, icon 📊, group "Quản lý", description "Tình hình công việc của cả team."
1. Filters: Từ ngày, Đến ngày `date_input(format="DD/MM/YYYY")`, default first and last day of the month of `today_vn()`; Phân loại
   `segmented_control`; Người làm as in 2.2 (plain state). `persist_state="session"` on the first three.
2. `get_overview(...)`. Catch only the "Từ ngày phải trước hoặc bằng Đến ngày." case, i.e. call inside `try` when
   `date_from > date_to` and `show_error`; otherwise let errors reach BasePage (BR-04 for a member). After an error nothing else is drawn.
3. "Xuất Excel": `download_button(lambda: feature.export_overview(request), label="Xuất Excel", file_name="cong-viec-so_<YYYYMMDD>_<YYYYMMDD>.xlsx", primary=True)`,
   drawn only when `total > 0` (a deferred download cannot show an error); `total == 0`: disabled `st.button("Xuất Excel")` with help
   "Không có việc nào để xuất. Hãy đổi bộ lọc."
4. `stat_row`: Tổng số việc, Hoàn thành, Đang mở, Trễ hạn, Tỷ lệ đúng hạn (`percent_text`).
5. `total == 0`: `empty_state("Không có việc nào trong khoảng ngày này.")` and stop (then `render_task_dialog`).
6. Two columns: `pie_chart(names="Phân loại", values="Số việc", labels=True)` titled "Tỷ trọng theo phân loại";
   `bar_chart(x="Người làm", y="Số việc", color="Trạng thái", stacked=True, labels=True)` titled "Số việc theo người và trạng thái".
   Rows ordered Chưa làm, Đang làm, Chờ người khác, Hoàn thành so colours stay fixed.
7. "Tổng hợp từng người" `data_table`: Người làm, Tổng số việc, Hoàn thành, Đang mở, Trễ hạn, Tỷ lệ đúng hạn (%) (text), Phát sinh,
   Định kỳ, Dự án, Số giờ dự kiến; last row Cả team as delivered.
8. "Việc trễ hạn" `task_table(selectable=False)`: Người làm, Tên việc (opens the detail), Deadline, Số ngày trễ, Trạng thái, Đang chờ,
   Số lần dời. None: "Không có việc trễ hạn."

## 6. Screen 6 - Cài đặt
`SettingsPage`, slug `cai-dat`, icon ⚙️, group "Quản lý", description "Thành viên, người nhận email và ngày nghỉ."
1. `get_settings_view(EmptyRequest())`; caption "Email nhắc việc gửi lúc 07:30, thứ 2 đến thứ 6, trừ ngày nghỉ."
2. Panel "Thành viên": 0.11 table, columns Dòng (disabled), Tên đăng nhập (`max_chars=50`, help "Đúng như tên đăng nhập vào ứng dụng"), Họ tên
   (100), Email (200), Nhận nhắc việc `CheckboxColumn(default=True)`, Nhận tổng hợp (`default=False`), Thứ tự
   `NumberColumn(format="%d", step=1, default=1)`, Còn làm (`default=True`). Caption "Không xóa thành viên: bỏ tick Còn làm khi người đó nghỉ."
   Rows sent as for the plan (a removed stored row is sent unchanged). "Lưu thành viên" (primary) -> `save_members`.
3. Panel "Ngày nghỉ": 0.11 table, Ngày `DateColumn`, Tên ngày nghỉ (`max_chars=100`). Rows sent = the rows on screen in order (a removed
   row IS deleted), followed by stored holidays that appeared after the buffer was taken, so a colleague's new day is not
   deleted. "Lưu ngày nghỉ" (primary) -> `save_holidays`.
4. Two separate nonces: saving one table must not empty unsaved typing in the other.
   No data: both tables are empty and ready to type in; no message box.

## 7. First load with no data (`test_pages_render.py`)
| Page | Calls on load | Shows |
|---|---|---|
| Việc của tôi | `list_my_tasks` | notice as `st.info`, or the empty state |
| Lịch tuần | `get_week` | notice / empty state |
| Dự án | `get_projects` | "Chưa có dự án nào." |
| Việc định kỳ | `list_recurring` | its empty text |
| Tổng quan | `get_overview` | tiles 0 and "-", empty state |
| Cài đặt | `get_settings_view` | two empty tables |

`get_task` and every write run only after a user action.

## 8. What this design needs from the backend
Lead: G1-G6 were accepted and sent to the backend; use the real DTOs.

| # | Need | Until it exists |
|---|---|---|
| G1 | `FormOptionsDTO.default_planned_date` (today or the next working day): the page does not know the holidays | next Monday-Friday from `today_vn()`; a holiday is then refused by BR-05 |
| G2 | `MemberStatusCountDTO` / `MemberSummaryDTO`: a distinct `full_name` when two members share a name (e.g. with the login name); otherwise their bars are added together | equal names merge in the chart |
| G3 | `save_members`, `save_holidays`: ignore a completely empty new row but count it in "Dòng <số>", as `save_project_plan` does | the page drops only trailing empty rows |
| G4 | `PlanRowDTO.priority = None` on a new row means Trung bình | - |
| G5 | Request DTOs without length / range limits of their own: pydantic messages are English; limits belong to the BR rules | `max_chars` prevents most of them |
| G6 | `save_project_plan` errors: `message` holds one "Dòng <số>: ..." per line | shown as delivered |

## 9. Assumptions (Giả định - giao diện)
- `MoveTasksResponse.message` already contains "Có <M> việc nằm sau deadline."; the page shows it unchanged.
- `ProjectsResponse.tasks` contains the cancelled and finished tasks of the project too.
- Deadline has no default in "Thêm việc": the user must choose it.
- After "Lưu" or "Đổi trạng thái" the detail window closes; after a link or a note it stays open.
- The manager's plan and the tick table are two tabs, because an editable table cannot have tick selection.
- "Việc định kỳ" is opened with the "Sửa" button of the row (chọn một dòng để sửa).
