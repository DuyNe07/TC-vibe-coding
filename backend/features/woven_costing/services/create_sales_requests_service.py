"""UC-60 Gửi yêu cầu Sales (extension 2026-12-02, BR-115, BR-118): one or many (unmatched rows of an OC file)."""

from datetime import date
from typing import Any

from backend.core.base import BaseService
from backend.core.exceptions import AppError
from backend.features.woven_costing.business.access_business import AccessBusiness
from backend.features.woven_costing.business.department_review_business import DepartmentReviewBusiness
from backend.features.woven_costing.business.email_business import EmailBusiness
from backend.features.woven_costing.dto.department_dto import CreateRequestsRequest, CreateRequestsResponse
from backend.features.woven_costing.models.department_review import SalesRequest
from backend.features.woven_costing.models.enums import RequestKind
from backend.features.woven_costing.repositories.costsheet_repository import CostsheetRepository
from backend.features.woven_costing.repositories.department_data import live_costsheets
from backend.features.woven_costing.repositories.department_repository import SalesRequestRepository
from backend.features.woven_costing.repositories.dyeing_job_repository import DyeingJobRepository
from backend.features.woven_costing.repositories.email_data import notify, outcome_texts


class CreateSalesRequestsService(BaseService[CreateRequestsRequest, CreateRequestsResponse]):
    exclusive = (SalesRequestRepository,)

    def __init__(self, today: date | None = None, mailer: Any = None) -> None:
        self.today = today or date.today()
        self._mailer = mailer

    def execute(self, request: CreateRequestsRequest) -> CreateRequestsResponse:
        access = AccessBusiness()
        user = self.current_user
        access.ensure_use_case(user, "UC-60")
        business = DepartmentReviewBusiness()
        department = request.department
        business.ensure_department(access.roles(user), department)
        repository = SalesRequestRepository()
        names = {s.sales_username: s.sales_name for s in live_costsheets()}
        names |= {j.sales_username: j.sales_name for j in DyeingJobRepository().list_all()}
        created: list[str] = []
        failed: list[str] = []
        by_sales: dict[str, list[SalesRequest]] = {}
        for item in request.items:
            label = item.oc_no or item.doc_id
            try:
                if request.from_report and not item.sales_username:  # BR-172 (2026-12-09)
                    failed.append(f"Dòng {item.oc_no.strip()}: vui lòng chọn Sales nhận yêu cầu.")
                    continue
                business.ensure_request(bool(item.sales_username), "Vui lòng chọn Sales nhận yêu cầu.")
                values = {"oc_no": item.oc_no.strip(), "item_code": item.item_code.strip(), "buyer": item.buyer.strip()}
                if item.kind == RequestKind.PRICE_OC:
                    business.ensure_request(bool(values["oc_no"]), "Vui lòng nhập Số OC.")
                    waiting = business.open_request(repository.list_all(), department, values["oc_no"])
                    if request.from_report and waiting is not None:  # BR-172 (2026-12-09)
                        failed.append(f"OC {values['oc_no']} đã có yêu cầu {waiting.request_no} đang chờ Sales.")
                        continue
                    business.ensure_request(
                        waiting is None,
                        f"OC {values['oc_no']} đã có yêu cầu đang chờ Sales ({waiting.request_no if waiting else ''}).",
                    )
                else:
                    if request.from_report and not item.doc_id:  # BR-202 (2026-12-21)
                        failed.append(f'Dòng {item.oc_no.strip()}: loại "Nhập OC cho phiếu" cần chọn phiếu.')
                        continue
                    waiting = business.open_request(repository.list_all(), department, values["oc_no"])
                    if request.from_report and waiting is not None:  # BR-202: no second request for the OC
                        failed.append(f"OC {values['oc_no']} đã có yêu cầu {waiting.request_no} đang chờ Sales.")
                        continue
                    sheet = CostsheetRepository().get(item.doc_id) if item.doc_id else None
                    business.ensure_request(sheet is not None, "Vui lòng chọn phiếu cần nhập OC.")
                    if sheet is not None:
                        label = sheet.label
                        values |= {"doc_id": sheet.id, "doc_no": sheet.costsheet_no, "version": sheet.version,
                                   "item_code": sheet.tcfno, "buyer": sheet.customer_name}  # fmt: skip
                number = business.next_request_no(department, repository.numbers(), self.today.year)
                saved = repository.add(
                    SalesRequest(
                        request_no=number, department=department, kind=item.kind, sales_username=item.sales_username,
                        sales_name=names.get(item.sales_username, item.sales_username), note=item.note.strip(),
                        created_by=access.username(user), created_by_name=access.display_name(user), **values,
                    )
                )  # fmt: skip
                created.append(number)
                by_sales.setdefault(saved.sales_username, []).append(saved)
            except AppError as exc:
                failed.append(f"{label}: {exc.message}" if label else exc.message)
        self.logger.info("UC-60 %s: %s created, %s refused", department.value, len(created), len(failed))
        sales = ", ".join(sorted({names.get(i.sales_username, i.sales_username) for i in request.items
                                  if i.sales_username}))  # fmt: skip
        if len(created) == 1 and not failed:
            message = f"Đã gửi yêu cầu {created[0]} cho {sales}."
        else:
            message = f"Đã gửi {len(created)} yêu cầu." + (f" {len(failed)} yêu cầu không gửi được." if failed else "")
        emails = EmailBusiness()  # BR-148 E-06: one e-mail per sales person
        who, name = access.username(user), access.display_name(user)
        self.end_exclusive()  # everything is stored: a slow mail server keeps nobody waiting
        note, warning = outcome_texts(
            notify(self._mailer or self.mailer, emails.resolve, emails.sales_requests(department.value, rows, name),
                   [sales], who, name)
            for sales, rows in by_sales.items()
        )  # fmt: skip
        return CreateRequestsResponse(created=created, failed=failed, message=message, email_note=note,
                                      email_warning=warning)  # fmt: skip
