"""Top layer of feature "Tính giá vải dệt". Pages call it through gateway.open(...). One method = one use case."""

from backend.core.base import BaseController, EmptyRequest, FileDownloadDTO, cached_query
from backend.core.jobs import scheduled
from backend.features.woven_costing.dto.common_dto import (
    MessageResponse,
)
from backend.features.woven_costing.dto.costsheet_dto import (
    ChangeFabricSourceRequest,
    CostsheetActionRequest,
    CostsheetInputRequest,
    CostsheetResponse,
    CreateCostsheetRequest,
    FabricSourceCompareResponse,
    GetCostsheetRequest,
    SaveOcRequest,
    UpdateFabricOverrideRequest,
)
from backend.features.woven_costing.dto.costsheet_import_dto import (
    CostsheetBatchCheckResponse,
    CostsheetBatchCreateRequest,
    CostsheetBatchCreateResponse,
    CostsheetBatchExportRequest,
    CostsheetFileRequest,
    CostsheetFilesRequest,
    CostsheetImportRequest,
    CostsheetImportResponse,
    CostsheetImportViewResponse,
)
from backend.features.woven_costing.dto.customer_factor_dto import (
    CustomerFactorListResponse,
    SaveCustomerFactorsRequest,
)
from backend.features.woven_costing.dto.department_dto import (
    BulkReviewItemsRequest,
    BulkReviewRequest,
    BulkReviewResponse,
    CloseRequestRequest,
    CreateRequestsRequest,
    CreateRequestsResponse,
    DocPendingReviewResponse,
    DocReviewRequest,
    DocReviewResponse,
    OcFileRequest,
    OcFileResponse,
    OcSearchRequest,
    OcSearchResponse,
    OcUploadRequest,
    OcUploadsResponse,
    RequestListRequest,
    RequestListResponse,
    ReviewActionRequest,
    ReviewActionResponse,
    ReviewExportRequest,
    ReviewListRequest,
    ReviewListResponse,
)
from backend.features.woven_costing.dto.dyeing_job_dto import (
    CreateDyeingJobRequest,
    DyeingJobActionRequest,
    DyeingJobInputRequest,
    DyeingJobListResponse,
    DyeingJobResponse,
    GetDyeingJobRequest,
    ListDyeingJobsRequest,
)
from backend.features.woven_costing.dto.dyeing_job_import_dto import (
    DyeingJobFileRequest,
    DyeingJobImportRequest,
    DyeingJobImportResponse,
    DyeingJobImportViewResponse,
)
from backend.features.woven_costing.dto.email_dto import (
    DeleteRecipientEmailRequest,
    EmailLogRequest,
    EmailLogResponse,
    MyEmailSettingsResponse,
    RecipientListResponse,
    RecipientOptionsResponse,
    ReportRecipientSettingsResponse,
    ReportRecipientsResponse,
    ResendEmailRequest,
    ResetReportRecipientsRequest,
    SaveMyEmailSettingsRequest,
    SaveRecipientEmailRequest,
    SaveReportRecipientsRequest,
    SendManualEmailRequest,
)
from backend.features.woven_costing.dto.fabric_dto import (
    FabricImportLogResponse,
    FabricImportPreviewResponse,
    FabricImportSaveResponse,
    PreviewFabricImportRequest,
    PrintLabelRequest,
    SaveFabricRequest,
    SaveFabricResponse,
    SearchFabricsRequest,
    SearchFabricsResponse,
)
from backend.features.woven_costing.dto.language_dto import (
    LanguageResponse,
    SetLanguageRequest,
    TranslationsResponse,
)
from backend.features.woven_costing.dto.list_dto import (
    AddCustomerRequest,
    AddCustomerResponse,
    AverageApprovalsRequest,
    AverageApprovalsResponse,
    BulkApproveRequest,
    BulkApproveResponse,
    CostsheetListResponse,
    CostsheetOptionsResponse,
    FilterApprovalsRequest,
    FilterApprovalsResponse,
    ListCostsheetsRequest,
    MyTasksResponse,
    StandardProcessRequest,
    StandardProcessResponse,
)
from backend.features.woven_costing.dto.master_dto import (
    CustomerImportRequest,
    CustomerImportResponse,
    CustomerListResponse,
    ExchangeRateListResponse,
    FabricFactorListResponse,
    HolidayListResponse,
    ListCustomersRequest,
    NormSetPreviewResponse,
    NormSetResponse,
    ParameterSetListResponse,
    ReportRateListResponse,
    SaveExchangeRateRequest,
    SaveFabricFactorRequest,
    SaveHolidayRequest,
    SaveNormSetRequest,
    SaveNormSetResponse,
    SaveParameterSetRequest,
    SaveReportRateRequest,
    UpdateCustomerRequest,
    ViewNormSetRequest,
)
from backend.features.woven_costing.dto.ping_dto import PingRequest, PingResponse
from backend.features.woven_costing.dto.process_ref_dto import (
    ProcessRefImportRequest,
    ProcessRefImportResponse,
    ProcessRefRequest,
    ProcessRefResponse,
    ProcessRefUploadsResponse,
    SuggestStagesRequest,
    SuggestStagesResponse,
)
from backend.features.woven_costing.dto.quote_dto import (
    ChemicalQuoteListRequest,
    ChemicalQuoteListResponse,
    ChemicalQuoteRequest,
    ChemicalQuoteResponse,
    CreateQuoteRequestRequest,
    GetQuoteRequest,
    ItemQuoteListRequest,
    ItemQuoteListResponse,
    ItemQuoteRequest,
    ItemQuoteResponse,
    PickQuoteRequest,
    PickQuoteResponse,
    PriceFilePreviewResponse,
    PriceFileRequest,
    PriceListRequest,
    PriceListResponse,
    QuoteActionResponse,
    QuoteFileRequest,
    QuoteFileResponse,
    QuoteOptionsRequest,
    QuoteOptionsResponse,
    QuoteRequestListRequest,
    QuoteRequestListResponse,
    RepriceRequest,
    RepriceResponse,
    ReviewQuotesRequest,
    SalesQuoteRequest,
    SaveBlendsRequest,
    SubmitQuotesRequest,
    UpdateQuoteRequestRequest,
)
from backend.features.woven_costing.dto.revenue_dto import (
    RevenueCompareRequest,
    RevenueCompareResponse,
    RevenueFileRequest,
    RevenueReportRequest,
    RevenueReportResponse,
    RevenueReviewRequest,
    RevenueReviewResponse,
)
from backend.features.woven_costing.dto.standard_dto import (
    DecideYarnNameRequest,
    ExportFabricDifferencesRequest,
    ListYarnNamesRequest,
    ResolveAdjustmentRequest,
    SaveStandardSourcesRequest,
    SaveStandardSourcesResponse,
    SaveYarnNamesRequest,
    SourceStatusRequest,
    SourceStatusResponse,
    YarnNameListResponse,
)
from backend.features.woven_costing.services.add_customer_service import AddCustomerService
from backend.features.woven_costing.services.approve_costsheet_service import ApproveCostsheetService
from backend.features.woven_costing.services.approve_costsheets_service import ApproveCostsheetsService
from backend.features.woven_costing.services.approve_dyeing_job_service import ApproveDyeingJobService
from backend.features.woven_costing.services.approve_dyeing_jobs_service import ApproveDyeingJobsService
from backend.features.woven_costing.services.average_approvals_service import AverageApprovalsService
from backend.features.woven_costing.services.bulk_review_items_service import BulkReviewItemsService
from backend.features.woven_costing.services.bulk_review_oc_file_service import BulkReviewOcFileService
from backend.features.woven_costing.services.calculate_chemical_quote_service import CalculateChemicalQuoteService
from backend.features.woven_costing.services.calculate_costsheet_service import CalculateCostsheetService
from backend.features.woven_costing.services.calculate_dyeing_job_service import CalculateDyeingJobService
from backend.features.woven_costing.services.calculate_item_quote_service import CalculateItemQuoteService
from backend.features.woven_costing.services.cancel_costsheet_service import CancelCostsheetService
from backend.features.woven_costing.services.cancel_dyeing_job_service import CancelDyeingJobService
from backend.features.woven_costing.services.change_fabric_source_service import ChangeFabricSourceService
from backend.features.woven_costing.services.check_costsheet_files_service import CheckCostsheetFilesService
from backend.features.woven_costing.services.close_sales_request_service import CloseSalesRequestService
from backend.features.woven_costing.services.compare_fabric_source_service import CompareFabricSourceService
from backend.features.woven_costing.services.compare_revenue_reports_service import CompareRevenueReportsService
from backend.features.woven_costing.services.copy_costsheet_service import CopyCostsheetService
from backend.features.woven_costing.services.copy_dyeing_job_service import CopyDyeingJobService
from backend.features.woven_costing.services.create_costsheet_from_excel_service import CreateCostsheetFromExcelService
from backend.features.woven_costing.services.create_costsheet_service import CreateCostsheetService
from backend.features.woven_costing.services.create_costsheets_from_files_service import (
    CreateCostsheetsFromFilesService,
)
from backend.features.woven_costing.services.create_dyeing_job_from_excel_service import (
    CreateDyeingJobFromExcelService,
)
from backend.features.woven_costing.services.create_dyeing_job_service import CreateDyeingJobService
from backend.features.woven_costing.services.create_quote_request_service import CreateQuoteRequestService
from backend.features.woven_costing.services.create_sales_requests_service import CreateSalesRequestsService
from backend.features.woven_costing.services.decide_yarn_name_service import DecideYarnNameService
from backend.features.woven_costing.services.delete_recipient_email_service import DeleteRecipientEmailService
from backend.features.woven_costing.services.download_chemical_price_template_service import (
    DownloadChemicalPriceTemplateService,
)
from backend.features.woven_costing.services.download_norm_template_service import DownloadNormTemplateService
from backend.features.woven_costing.services.download_oc_template_service import DownloadOcTemplateService
from backend.features.woven_costing.services.download_volume_template_service import DownloadVolumeTemplateService
from backend.features.woven_costing.services.export_chemical_quotes_service import ExportChemicalQuotesService
from backend.features.woven_costing.services.export_costsheet_batch_service import ExportCostsheetBatchService
from backend.features.woven_costing.services.export_costsheets_service import ExportCostsheetsService
from backend.features.woven_costing.services.export_department_service import ExportDepartmentService
from backend.features.woven_costing.services.export_dyeing_job_service import ExportDyeingJobService
from backend.features.woven_costing.services.export_fabric_differences_service import ExportFabricDifferencesService
from backend.features.woven_costing.services.export_item_quote_service import ExportItemQuoteService
from backend.features.woven_costing.services.export_revenue_compare_service import ExportRevenueCompareService
from backend.features.woven_costing.services.export_revenue_report_service import ExportRevenueReportService
from backend.features.woven_costing.services.export_sales_quote_service import ExportSalesQuoteService
from backend.features.woven_costing.services.filter_approvals_service import FilterApprovalsService
from backend.features.woven_costing.services.get_chemical_price_list_service import GetChemicalPriceListService
from backend.features.woven_costing.services.get_chemical_quote_service import GetChemicalQuoteService
from backend.features.woven_costing.services.get_costsheet_import_service import GetCostsheetImportService
from backend.features.woven_costing.services.get_costsheet_options_service import GetCostsheetOptionsService
from backend.features.woven_costing.services.get_costsheet_service import GetCostsheetService
from backend.features.woven_costing.services.get_doc_pending_reviews_service import GetDocPendingReviewsService
from backend.features.woven_costing.services.get_doc_review_service import GetDocReviewService
from backend.features.woven_costing.services.get_dyeing_job_import_service import GetDyeingJobImportService
from backend.features.woven_costing.services.get_dyeing_job_service import GetDyeingJobService
from backend.features.woven_costing.services.get_item_quote_service import GetItemQuoteService
from backend.features.woven_costing.services.get_my_email_settings_service import GetMyEmailSettingsService
from backend.features.woven_costing.services.get_my_language_service import GetMyLanguageService
from backend.features.woven_costing.services.get_oc_upload_service import GetOcUploadService
from backend.features.woven_costing.services.get_process_ref_service import GetProcessRefService
from backend.features.woven_costing.services.get_report_recipients_service import GetReportRecipientsService
from backend.features.woven_costing.services.get_revenue_report_service import GetRevenueReportService
from backend.features.woven_costing.services.get_source_status_service import GetSourceStatusService
from backend.features.woven_costing.services.get_standard_processes_service import GetStandardProcessesService
from backend.features.woven_costing.services.get_translations_service import GetTranslationsService
from backend.features.woven_costing.services.import_quote_file_service import ImportQuoteFileService
from backend.features.woven_costing.services.list_chemical_quotes_service import ListChemicalQuotesService
from backend.features.woven_costing.services.list_costsheets_service import ListCostsheetsService
from backend.features.woven_costing.services.list_customer_factors_service import ListCustomerFactorsService
from backend.features.woven_costing.services.list_customers_service import ListCustomersService
from backend.features.woven_costing.services.list_department_reviews_service import ListDepartmentReviewsService
from backend.features.woven_costing.services.list_dyeing_jobs_service import ListDyeingJobsService
from backend.features.woven_costing.services.list_email_log_service import ListEmailLogService
from backend.features.woven_costing.services.list_email_recipient_options_service import (
    ListEmailRecipientOptionsService,
)
from backend.features.woven_costing.services.list_exchange_rates_service import ListExchangeRatesService
from backend.features.woven_costing.services.list_fabric_factors_service import ListFabricFactorsService
from backend.features.woven_costing.services.list_fabric_imports_service import ListFabricImportsService
from backend.features.woven_costing.services.list_holidays_service import ListHolidaysService
from backend.features.woven_costing.services.list_item_quotes_service import ListItemQuotesService
from backend.features.woven_costing.services.list_my_tasks_service import ListMyTasksService
from backend.features.woven_costing.services.list_oc_uploads_service import ListOcUploadsService
from backend.features.woven_costing.services.list_parameter_sets_service import ListParameterSetsService
from backend.features.woven_costing.services.list_process_ref_uploads_service import ListProcessRefUploadsService
from backend.features.woven_costing.services.list_quote_options_service import ListQuoteOptionsService
from backend.features.woven_costing.services.list_quote_requests_service import ListQuoteRequestsService
from backend.features.woven_costing.services.list_recipient_emails_service import ListRecipientEmailsService
from backend.features.woven_costing.services.list_report_rates_service import ListReportRatesService
from backend.features.woven_costing.services.list_report_recipients_service import ListReportRecipientsService
from backend.features.woven_costing.services.list_sales_requests_service import ListSalesRequestsService
from backend.features.woven_costing.services.list_yarn_names_service import ListYarnNamesService
from backend.features.woven_costing.services.lock_revenue_report_service import LockRevenueReportService
from backend.features.woven_costing.services.new_version_service import NewVersionService
from backend.features.woven_costing.services.pick_quote_service import PickQuoteService
from backend.features.woven_costing.services.ping_service import PingService
from backend.features.woven_costing.services.preview_chemical_prices_service import PreviewChemicalPricesService
from backend.features.woven_costing.services.preview_costsheet_import_service import PreviewCostsheetImportService
from backend.features.woven_costing.services.preview_customer_import_service import PreviewCustomerImportService
from backend.features.woven_costing.services.preview_dyeing_job_import_service import PreviewDyeingJobImportService
from backend.features.woven_costing.services.preview_fabric_import_service import PreviewFabricImportService
from backend.features.woven_costing.services.preview_norm_set_service import PreviewNormSetService
from backend.features.woven_costing.services.preview_oc_file_service import PreviewOcFileService
from backend.features.woven_costing.services.preview_process_ref_service import PreviewProcessRefService
from backend.features.woven_costing.services.preview_quote_file_service import PreviewQuoteFileService
from backend.features.woven_costing.services.preview_quote_repricing_service import PreviewQuoteRepricingService
from backend.features.woven_costing.services.preview_revenue_report_service import PreviewRevenueReportService
from backend.features.woven_costing.services.print_label_service import PrintLabelService
from backend.features.woven_costing.services.recalculate_revenue_report_service import RecalculateRevenueReportService
from backend.features.woven_costing.services.recall_costsheet_service import RecallCostsheetService
from backend.features.woven_costing.services.recall_dyeing_job_service import RecallDyeingJobService
from backend.features.woven_costing.services.reprice_quotes_service import RepriceQuotesService
from backend.features.woven_costing.services.resend_email_service import ResendEmailService
from backend.features.woven_costing.services.reset_report_recipients_service import ResetReportRecipientsService
from backend.features.woven_costing.services.resolve_adjustment_service import ResolveAdjustmentService
from backend.features.woven_costing.services.return_costsheet_service import ReturnCostsheetService
from backend.features.woven_costing.services.return_dyeing_job_service import ReturnDyeingJobService
from backend.features.woven_costing.services.review_document_service import ReviewDocumentService
from backend.features.woven_costing.services.review_quotes_service import ReviewQuotesService
from backend.features.woven_costing.services.review_revenue_lines_service import ReviewRevenueLinesService
from backend.features.woven_costing.services.save_chemical_blends_service import SaveChemicalBlendsService
from backend.features.woven_costing.services.save_chemical_prices_service import SaveChemicalPricesService
from backend.features.woven_costing.services.save_chemical_quote_service import SaveChemicalQuoteService
from backend.features.woven_costing.services.save_customer_factors_service import SaveCustomerFactorsService
from backend.features.woven_costing.services.save_customer_import_service import SaveCustomerImportService
from backend.features.woven_costing.services.save_draft_service import SaveDraftService
from backend.features.woven_costing.services.save_dyeing_job_service import SaveDyeingJobService
from backend.features.woven_costing.services.save_exchange_rate_service import SaveExchangeRateService
from backend.features.woven_costing.services.save_fabric_factor_service import SaveFabricFactorService
from backend.features.woven_costing.services.save_fabric_import_service import SaveFabricImportService
from backend.features.woven_costing.services.save_fabric_service import SaveFabricService
from backend.features.woven_costing.services.save_holiday_service import SaveHolidayService
from backend.features.woven_costing.services.save_item_quote_service import SaveItemQuoteService
from backend.features.woven_costing.services.save_my_email_settings_service import SaveMyEmailSettingsService
from backend.features.woven_costing.services.save_norm_set_service import SaveNormSetService
from backend.features.woven_costing.services.save_oc_file_service import SaveOcFileService
from backend.features.woven_costing.services.save_oc_service import SaveOcService
from backend.features.woven_costing.services.save_parameter_set_service import SaveParameterSetService
from backend.features.woven_costing.services.save_process_ref_service import SaveProcessRefService
from backend.features.woven_costing.services.save_recipient_email_service import SaveRecipientEmailService
from backend.features.woven_costing.services.save_report_rate_service import SaveReportRateService
from backend.features.woven_costing.services.save_report_recipients_service import SaveReportRecipientsService
from backend.features.woven_costing.services.save_revenue_plan_service import SaveRevenuePlanService
from backend.features.woven_costing.services.save_revenue_report_service import SaveRevenueReportService
from backend.features.woven_costing.services.save_standard_sources_service import SaveStandardSourcesService
from backend.features.woven_costing.services.save_yarn_names_service import SaveYarnNamesService
from backend.features.woven_costing.services.search_fabrics_service import SearchFabricsService
from backend.features.woven_costing.services.search_oc_service import SearchOcService
from backend.features.woven_costing.services.send_manual_email_service import SendManualEmailService
from backend.features.woven_costing.services.send_morning_tasks_service import SendMorningTasksService
from backend.features.woven_costing.services.set_my_language_service import SetMyLanguageService
from backend.features.woven_costing.services.submit_costsheet_service import SubmitCostsheetService
from backend.features.woven_costing.services.submit_dyeing_job_service import SubmitDyeingJobService
from backend.features.woven_costing.services.submit_quotes_service import SubmitQuotesService
from backend.features.woven_costing.services.suggest_process_stages_service import SuggestProcessStagesService
from backend.features.woven_costing.services.update_customer_service import UpdateCustomerService
from backend.features.woven_costing.services.update_fabric_override_service import UpdateFabricOverrideService
from backend.features.woven_costing.services.update_quote_request_service import UpdateQuoteRequestService
from backend.features.woven_costing.services.view_norm_set_service import ViewNormSetService


class WovenCostingController(BaseController):
    def ping(self, request: PingRequest) -> PingResponse:
        """Kiểm tra kết nối backend (scaffold)."""
        return PingService().handle(request)

    def preview_fabric_import(self, request: PreviewFabricImportRequest) -> FabricImportPreviewResponse:
        """UC-01 Kiểm tra dữ liệu vải Peace / WFX."""
        return PreviewFabricImportService().handle(request)

    def save_fabric_import(self, request: PreviewFabricImportRequest) -> FabricImportSaveResponse:
        """UC-02 Lưu dữ liệu vải."""
        return SaveFabricImportService().handle(request)

    def save_fabric(self, request: SaveFabricRequest) -> SaveFabricResponse:
        """UC-03 Nhập nhanh / sửa mã vải."""
        return SaveFabricService().handle(request)

    @cached_query
    def search_fabrics(self, request: SearchFabricsRequest) -> SearchFabricsResponse:
        """UC-04 Tra cứu mã vải."""
        return SearchFabricsService().handle(request)

    def save_exchange_rate(self, request: SaveExchangeRateRequest) -> MessageResponse:
        """UC-05 Cập nhật tỷ giá tháng."""
        return SaveExchangeRateService().handle(request)

    @cached_query
    def download_norm_template(self, request: EmptyRequest) -> FileDownloadDTO:
        """UC-06 Tải file mẫu bộ định mức."""
        return DownloadNormTemplateService().handle(request)

    def save_norm_set(self, request: SaveNormSetRequest) -> SaveNormSetResponse:
        """UC-07 Kiểm tra và lưu bộ định mức mới."""
        return SaveNormSetService().handle(request)

    @cached_query
    def view_norm_set(self, request: ViewNormSetRequest) -> NormSetResponse:
        """UC-08 Xem bộ định mức."""
        return ViewNormSetService().handle(request)

    def save_parameter_set(self, request: SaveParameterSetRequest) -> MessageResponse:
        """UC-09 Cập nhật bộ tham số chung."""
        return SaveParameterSetService().handle(request)

    def save_fabric_factor(self, request: SaveFabricFactorRequest) -> MessageResponse:
        """UC-10 Quản lý hệ số theo mã hàng."""
        return SaveFabricFactorService().handle(request)

    def save_customer_factors(self, request: SaveCustomerFactorsRequest) -> MessageResponse:
        """UC-111 Quản lý hệ số theo khách hàng."""
        return SaveCustomerFactorsService().handle(request)

    def save_holiday(self, request: SaveHolidayRequest) -> MessageResponse:
        """UC-11 Quản lý ngày lễ."""
        return SaveHolidayService().handle(request)

    def save_customer_import(self, request: CustomerImportRequest) -> CustomerImportResponse:
        """UC-12 Tải danh sách khách hàng ban đầu."""
        return SaveCustomerImportService().handle(request)

    def update_customer(self, request: UpdateCustomerRequest) -> MessageResponse:
        """UC-13 Sửa khách hàng."""
        return UpdateCustomerService().handle(request)

    def update_fabric_override(self, request: UpdateFabricOverrideRequest) -> CostsheetResponse:
        """UC-14 Sửa thông số vải trên costsheet (mã nhập tay)."""
        return UpdateFabricOverrideService().handle(request)

    def compare_fabric_source(self, request: ChangeFabricSourceRequest) -> FabricSourceCompareResponse:
        """UC-114 So sánh hai nguồn mã vải, tính thử (chưa lưu)."""
        return CompareFabricSourceService().handle(request)

    def change_fabric_source(self, request: ChangeFabricSourceRequest) -> CostsheetResponse:
        """UC-114 Đổi nguồn thông số vải trên phiếu."""
        return ChangeFabricSourceService().handle(request)

    @cached_query
    def get_source_status(self, request: SourceStatusRequest) -> SourceStatusResponse:
        """BR-241 Nguồn chuẩn của mã vải trên phiếu, giá theo hai nguồn khi chưa chốt."""
        return GetSourceStatusService().handle(request)

    def save_standard_sources(self, request: SaveStandardSourcesRequest) -> SaveStandardSourcesResponse:
        """UC-118 Chốt nguồn chuẩn của mã vải."""
        return SaveStandardSourcesService().handle(request)

    @cached_query
    def list_yarn_names(self, request: ListYarnNamesRequest) -> YarnNameListResponse:
        """UC-117 Danh sách tên sợi tương đương."""
        return ListYarnNamesService().handle(request)

    def save_yarn_names(self, request: SaveYarnNamesRequest) -> MessageResponse:
        """UC-115 / UC-117 Gửi SO xác nhận hoặc ghép tên sợi."""
        return SaveYarnNamesService().handle(request)

    def decide_yarn_name(self, request: DecideYarnNameRequest) -> MessageResponse:
        """UC-116 / UC-117 SO trả lời hoặc bỏ ghép tên sợi."""
        return DecideYarnNameService().handle(request)

    @cached_query
    def export_fabric_differences(self, request: ExportFabricDifferencesRequest) -> FileDownloadDTO:
        """BR-238 Xuất danh sách mã vải hai nguồn khác sợi."""
        return ExportFabricDifferencesService().handle(request)

    def resolve_adjustment(self, request: ResolveAdjustmentRequest) -> CostsheetResponse:
        """UC-119 Xử lý một mục cần điều chỉnh."""
        return ResolveAdjustmentService().handle(request)

    def create_costsheet(self, request: CreateCostsheetRequest) -> CostsheetResponse:
        """UC-15 Tạo costsheet mới."""
        return CreateCostsheetService().handle(request)

    def calculate_costsheet(self, request: CostsheetInputRequest) -> CostsheetResponse:
        """UC-16 Tính / tính lại costsheet."""
        return CalculateCostsheetService().handle(request)

    def save_draft(self, request: CostsheetInputRequest) -> CostsheetResponse:
        """UC-17 Lưu nháp."""
        return SaveDraftService().handle(request)

    def add_customer(self, request: AddCustomerRequest) -> AddCustomerResponse:
        """UC-18 Thêm khách hàng mới."""
        return AddCustomerService().handle(request)

    def copy_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-19 Sao chép costsheet."""
        return CopyCostsheetService().handle(request)

    def submit_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-20 Gửi duyệt."""
        return SubmitCostsheetService().handle(request)

    def approve_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-21 Duyệt costsheet."""
        return ApproveCostsheetService().handle(request)

    def return_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-22 Trả lại costsheet."""
        return ReturnCostsheetService().handle(request)

    def recall_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-49 Rút lại costsheet đang chờ duyệt về Nháp (2026-11-30)."""
        return RecallCostsheetService().handle(request)

    def new_version(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-23 Tạo phiên bản mới."""
        return NewVersionService().handle(request)

    def save_oc(self, request: SaveOcRequest) -> CostsheetResponse:
        """UC-24 Nhập / sửa OC và chốt đơn."""
        return SaveOcService().handle(request)

    def cancel_costsheet(self, request: CostsheetActionRequest) -> CostsheetResponse:
        """UC-25 Hủy costsheet."""
        return CancelCostsheetService().handle(request)

    def print_label(self, request: PrintLabelRequest) -> FileDownloadDTO:
        """UC-26 In nhãn thông số vải."""
        return PrintLabelService().handle(request)

    def list_costsheets(self, request: ListCostsheetsRequest) -> CostsheetListResponse:
        """UC-27 Danh sách costsheet."""
        return ListCostsheetsService().handle(request)

    def export_costsheets(self, request: ListCostsheetsRequest) -> FileDownloadDTO:
        """UC-28 Xuất danh sách costsheet ra Excel."""
        return ExportCostsheetsService().handle(request)

    def get_costsheet(self, request: GetCostsheetRequest) -> CostsheetResponse:
        """UC-29 Xem costsheet."""
        return GetCostsheetService().handle(request)

    def list_my_tasks(self, request: EmptyRequest) -> MyTasksResponse:
        """UC-30 Việc chờ tôi."""
        return ListMyTasksService().handle(request)

    def filter_approvals(self, request: FilterApprovalsRequest) -> FilterApprovalsResponse:
        """UC-109 Lọc bảng chờ duyệt (BR-218)."""
        return FilterApprovalsService().handle(request)

    def average_approvals(self, request: AverageApprovalsRequest) -> AverageApprovalsResponse:
        """UC-109 Số trung bình của các phiếu đang tick (BR-219)."""
        return AverageApprovalsService().handle(request)

    @cached_query
    def list_exchange_rates(self, request: EmptyRequest) -> ExchangeRateListResponse:
        """UC-31 Xem danh sách tỷ giá."""
        return ListExchangeRatesService().handle(request)

    @cached_query
    def list_parameter_sets(self, request: EmptyRequest) -> ParameterSetListResponse:
        """UC-32 Xem các bộ tham số chung."""
        return ListParameterSetsService().handle(request)

    @cached_query
    def list_fabric_factors(self, request: EmptyRequest) -> FabricFactorListResponse:
        """UC-33 Xem hệ số theo mã hàng."""
        return ListFabricFactorsService().handle(request)

    @cached_query
    def list_customer_factors(self, request: EmptyRequest) -> CustomerFactorListResponse:
        """UC-111 Xem hệ số theo khách hàng."""
        return ListCustomerFactorsService().handle(request)

    @cached_query
    def list_holidays(self, request: EmptyRequest) -> HolidayListResponse:
        """UC-34 Xem ngày lễ."""
        return ListHolidaysService().handle(request)

    @cached_query
    def list_customers(self, request: ListCustomersRequest) -> CustomerListResponse:
        """UC-35 Tra cứu khách hàng."""
        return ListCustomersService().handle(request)

    def preview_customer_import(self, request: CustomerImportRequest) -> CustomerImportResponse:
        """UC-36 Xem trước danh sách khách hàng (chưa lưu)."""
        return PreviewCustomerImportService().handle(request)

    def preview_norm_set(self, request: SaveNormSetRequest) -> NormSetPreviewResponse:
        """UC-37 Kiểm tra bộ định mức (chưa lưu)."""
        return PreviewNormSetService().handle(request)

    def get_costsheet_options(self, request: EmptyRequest) -> CostsheetOptionsResponse:
        """UC-38 Lấy danh mục cho costsheet."""
        return GetCostsheetOptionsService().handle(request)

    @cached_query
    def get_standard_processes(self, request: StandardProcessRequest) -> StandardProcessResponse:
        """UC-51 Lấy quy trình nhuộm chuẩn theo bộ định mức (BR-105)."""
        return GetStandardProcessesService().handle(request)

    # ---- 2026-11-30 dyeing process reference of the plant ("quy trình ngành") ---------------------------------------
    def preview_process_ref(self, request: ProcessRefImportRequest) -> ProcessRefImportResponse:
        """UC-52 Kiểm tra file quy trình ngành (chưa lưu)."""
        return PreviewProcessRefService().handle(request)

    def save_process_ref(self, request: ProcessRefImportRequest) -> ProcessRefImportResponse:
        """UC-53 Lưu file quy trình ngành."""
        return SaveProcessRefService().handle(request)

    @cached_query
    def list_process_ref_uploads(self, request: EmptyRequest) -> ProcessRefUploadsResponse:
        """UC-53 Các lần tải quy trình ngành (Màn hình 5)."""
        return ListProcessRefUploadsService().handle(request)

    @cached_query
    def get_process_reference(self, request: ProcessRefRequest) -> ProcessRefResponse:
        """UC-54 Xem Process reference của mã hàng (BR-107)."""
        return GetProcessRefService().handle(request)

    def suggest_process_stages(self, request: SuggestStagesRequest) -> SuggestStagesResponse:
        """UC-55 Lấy công đoạn từ Process reference (BR-109, chưa lưu)."""
        return SuggestProcessStagesService().handle(request)

    @cached_query
    def list_fabric_imports(self, request: EmptyRequest) -> FabricImportLogResponse:
        """UC-39 Xem lịch sử cập nhật dữ liệu vải."""
        return ListFabricImportsService().handle(request)

    # ---- 2026-11-25 dyeing job order ("phiếu gia công nhuộm", Screen 8) -------------------------------------------
    def create_dyeing_job(self, request: CreateDyeingJobRequest) -> DyeingJobResponse:
        """UC-40 Tạo phiếu gia công nhuộm."""
        return CreateDyeingJobService().handle(request)

    def calculate_dyeing_job(self, request: DyeingJobInputRequest) -> DyeingJobResponse:
        """UC-41 Tính phiếu gia công nhuộm (chưa lưu)."""
        return CalculateDyeingJobService().handle(request)

    def save_dyeing_job(self, request: DyeingJobInputRequest) -> DyeingJobResponse:
        """UC-42 Lưu nháp phiếu gia công nhuộm."""
        return SaveDyeingJobService().handle(request)

    def submit_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-43 Gửi duyệt phiếu gia công nhuộm."""
        return SubmitDyeingJobService().handle(request)

    def approve_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-43 Duyệt phiếu gia công nhuộm."""
        return ApproveDyeingJobService().handle(request)

    def return_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-43 Trả lại phiếu gia công nhuộm."""
        return ReturnDyeingJobService().handle(request)

    def recall_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-50 Rút lại phiếu gia công nhuộm đang chờ duyệt về Nháp (2026-11-30)."""
        return RecallDyeingJobService().handle(request)

    def cancel_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-43 Hủy phiếu gia công nhuộm."""
        return CancelDyeingJobService().handle(request)

    def list_dyeing_jobs(self, request: ListDyeingJobsRequest) -> DyeingJobListResponse:
        """UC-44 Danh sách phiếu gia công nhuộm."""
        return ListDyeingJobsService().handle(request)

    def get_dyeing_job(self, request: GetDyeingJobRequest) -> DyeingJobResponse:
        """UC-44 Xem phiếu gia công nhuộm."""
        return GetDyeingJobService().handle(request)

    def copy_dyeing_job(self, request: DyeingJobActionRequest) -> DyeingJobResponse:
        """UC-45 Sao chép phiếu gia công nhuộm."""
        return CopyDyeingJobService().handle(request)

    def export_dyeing_job(self, request: GetDyeingJobRequest) -> FileDownloadDTO:
        """UC-46 Xuất bảng giá gia công nhuộm ra Excel."""
        return ExportDyeingJobService().handle(request)

    def approve_costsheets(self, request: BulkApproveRequest) -> BulkApproveResponse:
        """UC-47 Duyệt nhiều costsheet một lần (2026-11-27)."""
        return ApproveCostsheetsService().handle(request)

    def approve_dyeing_jobs(self, request: BulkApproveRequest) -> BulkApproveResponse:
        """UC-48 Duyệt nhiều phiếu gia công nhuộm một lần (2026-11-27)."""
        return ApproveDyeingJobsService().handle(request)

    # ---- 2026-12-02 department review (Screens 9, 10) -------------------------------------------------------------
    def list_department_reviews(self, request: ReviewListRequest) -> ReviewListResponse:
        """UC-56 Danh sách chờ ngành kiểm (not cached: refreshes the requests, BR-115)."""
        return ListDepartmentReviewsService().handle(request)

    def review_document(self, request: ReviewActionRequest) -> ReviewActionResponse:
        """UC-57 Ngành duyệt / UC-58 Ngành từ chối."""
        return ReviewDocumentService().handle(request)

    def bulk_review_items(self, request: BulkReviewItemsRequest) -> BulkReviewResponse:
        """UC-57 / UC-58 nhiều dòng từ bảng duyệt."""
        return BulkReviewItemsService().handle(request)

    def search_oc(self, request: OcSearchRequest) -> OcSearchResponse:
        """UC-59 Tìm phiếu theo Số OC."""
        return SearchOcService().handle(request)

    def create_sales_requests(self, request: CreateRequestsRequest) -> CreateRequestsResponse:
        """UC-60 Gửi yêu cầu Sales."""
        return CreateSalesRequestsService().handle(request)

    def list_sales_requests(self, request: RequestListRequest) -> RequestListResponse:
        """UC-64 Danh sách yêu cầu Sales."""
        return ListSalesRequestsService().handle(request)

    def close_sales_request(self, request: CloseRequestRequest) -> ReviewActionResponse:
        """UC-64 Đóng yêu cầu."""
        return CloseSalesRequestService().handle(request)

    def preview_oc_file(self, request: OcFileRequest) -> OcFileResponse:
        """UC-61 Kiểm tra file OC ngành (chưa lưu)."""
        return PreviewOcFileService().handle(request)

    def download_oc_template(self, request: EmptyRequest) -> FileDownloadDTO:
        """UC-61 Tải file mẫu file OC ngành (F-11)."""
        return DownloadOcTemplateService().handle(request)

    def save_oc_file(self, request: OcFileRequest) -> OcFileResponse:
        """UC-62 Lưu file OC ngành."""
        return SaveOcFileService().handle(request)

    def list_oc_uploads(self, request: OcUploadRequest) -> OcUploadsResponse:
        """UC-62 Các lần tải file OC."""
        return ListOcUploadsService().handle(request)

    def get_oc_upload(self, request: OcUploadRequest) -> OcFileResponse:
        """UC-62 Kết quả ghép của một lần tải file OC."""
        return GetOcUploadService().handle(request)

    def bulk_review_oc_file(self, request: BulkReviewRequest) -> BulkReviewResponse:
        """UC-63 Duyệt hàng loạt từ file OC."""
        return BulkReviewOcFileService().handle(request)

    def get_doc_review(self, request: DocReviewRequest) -> DocReviewResponse:
        """Màn hình 2 / 8: dòng "Kiểm của ngành"."""
        return GetDocReviewService().handle(request)

    def get_doc_pending_reviews(self, request: DocReviewRequest) -> DocPendingReviewResponse:
        """UC-100 (2026-12-08): khung "Duyệt giá ngành" trên Màn hình 2 / 8 (depends on the user: not cached)."""
        return GetDocPendingReviewsService().handle(request)

    # ---- 2026-12-02 department revenue report (Screen 11) ---------------------------------------------------------
    def get_revenue_report(self, request: RevenueReportRequest) -> RevenueReportResponse:
        """UC-66 Xem báo cáo doanh thu ngành."""
        return GetRevenueReportService().handle(request)

    def preview_revenue_report(self, request: RevenueFileRequest) -> RevenueReportResponse:
        """UC-65 Kiểm tra file sản lượng (chưa lưu)."""
        return PreviewRevenueReportService().handle(request)

    def save_revenue_report(self, request: RevenueFileRequest) -> RevenueReportResponse:
        """UC-65 Lưu báo cáo doanh thu ngành."""
        return SaveRevenueReportService().handle(request)

    def recalculate_revenue_report(self, request: RevenueReportRequest) -> RevenueReportResponse:
        """UC-101 (2026-12-09) Tính lại báo cáo doanh thu từ các dòng đã lưu (BR-173)."""
        return RecalculateRevenueReportService().handle(request)

    def lock_revenue_report(self, request: RevenueReportRequest) -> MessageResponse:
        """UC-67 Chốt tháng."""
        return LockRevenueReportService().handle(request)

    def export_revenue_report(self, request: RevenueReportRequest) -> FileDownloadDTO:
        """UC-68 Xuất Excel báo cáo doanh thu ngành (F-14)."""
        return ExportRevenueReportService().handle(request)

    def download_volume_template(self, request: EmptyRequest) -> FileDownloadDTO:
        """UC-65 Tải file mẫu sản lượng (F-13)."""
        return DownloadVolumeTemplateService().handle(request)

    # ---- 2026-12-21 revenue report: plans, comparison, checks on the report, report rate of the year -----------------
    def save_revenue_plan(self, request: RevenueFileRequest) -> RevenueReportResponse:
        """UC-107 Lưu báo cáo kế hoạch (BR-203)."""
        return SaveRevenuePlanService().handle(request)

    def review_revenue_lines(self, request: RevenueReviewRequest) -> RevenueReviewResponse:
        """UC-105 Ngành duyệt / từ chối ngay trên báo cáo doanh thu (BR-197)."""
        return ReviewRevenueLinesService().handle(request)

    def compare_revenue_reports(self, request: RevenueCompareRequest) -> RevenueCompareResponse:
        """UC-108 So sánh 2 bản báo cáo doanh thu (BR-204)."""
        return CompareRevenueReportsService().handle(request)

    def export_revenue_compare(self, request: RevenueCompareRequest) -> FileDownloadDTO:
        """UC-108 Xuất Excel so sánh (F-22)."""
        return ExportRevenueCompareService().handle(request)

    def save_report_rate(self, request: SaveReportRateRequest) -> MessageResponse:
        """UC-106 Tỷ giá báo cáo ngành theo năm (BR-200)."""
        return SaveReportRateService().handle(request)

    @cached_query
    def list_report_rates(self, request: EmptyRequest) -> ReportRateListResponse:
        """Màn hình 6: tỷ giá báo cáo ngành theo năm (BR-200)."""
        return ListReportRatesService().handle(request)

    def export_department(self, request: ReviewExportRequest) -> FileDownloadDTO:
        """F-12 Xuất Excel danh sách kiểm của ngành và yêu cầu Sales."""
        return ExportDepartmentService().handle(request)

    # ---- 2026-12-02 costsheet from the sales Excel file (Screen 1 / Screen 2) -------------------------------------
    def preview_costsheet_import(self, request: CostsheetFileRequest) -> CostsheetImportResponse:
        """UC-69 Kiểm tra file costsheet Excel (chưa lưu)."""
        return PreviewCostsheetImportService().handle(request)

    def create_costsheet_from_excel(self, request: CostsheetFileRequest) -> CostsheetImportResponse:
        """UC-70 Tạo costsheet nháp từ file Excel."""
        return CreateCostsheetFromExcelService().handle(request)

    # ---- 2026-12-10 several costsheet files in one upload (Screen 1) ----------------------------------------------
    def check_costsheet_files(self, request: CostsheetFilesRequest) -> CostsheetBatchCheckResponse:
        """UC-103 Kiểm tra nhiều file costsheet Excel (chưa lưu)."""
        return CheckCostsheetFilesService().handle(request)

    def create_costsheets_from_files(self, request: CostsheetBatchCreateRequest) -> CostsheetBatchCreateResponse:
        """UC-104 Tạo các costsheet nháp từ nhiều file."""
        return CreateCostsheetsFromFilesService().handle(request)

    def export_costsheet_batch(self, request: CostsheetBatchExportRequest) -> FileDownloadDTO:
        """F-21 Tải kết quả tải nhiều file (Excel)."""
        return ExportCostsheetBatchService().handle(request)

    # ---- 2026-12-03 phase 2: quotes of the TCDN dyeing plant (Screens 12..15, Screens 2 / 3 / 8) --------------------
    def get_chemical_price_list(self, request: PriceListRequest) -> PriceListResponse:
        """UC-74 Xem bảng đơn giá hóa chất."""
        return GetChemicalPriceListService().handle(request)

    def preview_chemical_prices(self, request: PriceFileRequest) -> PriceFilePreviewResponse:
        """UC-72 Kiểm tra file đơn giá hóa chất (chưa lưu)."""
        return PreviewChemicalPricesService().handle(request)

    def save_chemical_prices(self, request: PriceFileRequest) -> MessageResponse:
        """UC-73 Lưu bảng đơn giá hóa chất."""
        return SaveChemicalPricesService().handle(request)

    def download_chemical_price_template(self, request: PriceListRequest) -> FileDownloadDTO:
        """UC-74 Tải file mẫu đơn giá hóa chất (F-16)."""
        return DownloadChemicalPriceTemplateService().handle(request)

    def save_chemical_blends(self, request: SaveBlendsRequest) -> MessageResponse:
        """UC-74 Lưu hóa chất pha (4.32b)."""
        return SaveChemicalBlendsService().handle(request)

    def preview_quote_file(self, request: QuoteFileRequest) -> QuoteFileResponse:
        """UC-75 Kiểm tra file báo giá hóa chất của ngành (chưa lưu)."""
        return PreviewQuoteFileService().handle(request)

    def import_quote_file(self, request: QuoteFileRequest) -> QuoteFileResponse:
        """UC-75 Lưu file báo giá hóa chất của ngành."""
        return ImportQuoteFileService().handle(request)

    def list_chemical_quotes(self, request: ChemicalQuoteListRequest) -> ChemicalQuoteListResponse:
        """UC-80 Danh sách báo giá hóa chất."""
        return ListChemicalQuotesService().handle(request)

    def get_chemical_quote(self, request: GetQuoteRequest) -> ChemicalQuoteResponse:
        """UC-80 Xem 1 dòng báo giá hóa chất."""
        return GetChemicalQuoteService().handle(request)

    def calculate_chemical_quote(self, request: ChemicalQuoteRequest) -> ChemicalQuoteResponse:
        """UC-76 Tính giá dòng báo giá hóa chất đang nhập (chưa lưu)."""
        return CalculateChemicalQuoteService().handle(request)

    def save_chemical_quote(self, request: ChemicalQuoteRequest) -> ChemicalQuoteResponse:
        """UC-76 Lưu nháp báo giá hóa chất."""
        return SaveChemicalQuoteService().handle(request)

    def submit_quotes(self, request: SubmitQuotesRequest) -> QuoteActionResponse:
        """UC-77 Gửi duyệt báo giá."""
        return SubmitQuotesService().handle(request)

    def review_quotes(self, request: ReviewQuotesRequest) -> QuoteActionResponse:
        """UC-78 Duyệt / trả lại / ngưng dùng báo giá."""
        return ReviewQuotesService().handle(request)

    def preview_quote_repricing(self, request: RepriceRequest) -> RepriceResponse:
        """UC-79 Tính lại theo giá mới (xem chênh lệch)."""
        return PreviewQuoteRepricingService().handle(request)

    def reprice_quotes(self, request: RepriceRequest) -> QuoteActionResponse:
        """UC-79 Tạo phiên bản mới chờ duyệt theo giá mới."""
        return RepriceQuotesService().handle(request)

    def export_chemical_quotes(self, request: ChemicalQuoteListRequest) -> FileDownloadDTO:
        """UC-80 Xuất Excel báo giá hóa chất."""
        return ExportChemicalQuotesService().handle(request)

    def export_sales_quote(self, request: SalesQuoteRequest) -> FileDownloadDTO:
        """UC-81 Báo giá cho Sales (F-18)."""
        return ExportSalesQuoteService().handle(request)

    def list_item_quotes(self, request: ItemQuoteListRequest) -> ItemQuoteListResponse:
        """UC-84 Danh sách báo giá từng mặt hàng."""
        return ListItemQuotesService().handle(request)

    def get_item_quote(self, request: GetQuoteRequest) -> ItemQuoteResponse:
        """UC-84 Xem báo giá từng mặt hàng."""
        return GetItemQuoteService().handle(request)

    def calculate_item_quote(self, request: ItemQuoteRequest) -> ItemQuoteResponse:
        """UC-83 Tính báo giá từng mặt hàng (chưa lưu)."""
        return CalculateItemQuoteService().handle(request)

    def save_item_quote(self, request: ItemQuoteRequest) -> ItemQuoteResponse:
        """UC-82 Lưu nháp báo giá từng mặt hàng."""
        return SaveItemQuoteService().handle(request)

    def export_item_quote(self, request: GetQuoteRequest) -> FileDownloadDTO:
        """UC-84 Xuất Excel báo giá từng mặt hàng (F-19)."""
        return ExportItemQuoteService().handle(request)

    def list_quote_options(self, request: QuoteOptionsRequest) -> QuoteOptionsResponse:
        """UC-85 / UC-86 Các giá Sales chọn được."""
        return ListQuoteOptionsService().handle(request)

    def pick_quote(self, request: PickQuoteRequest) -> PickQuoteResponse:
        """UC-85 / UC-86 Dùng giá này."""
        return PickQuoteService().handle(request)

    def create_quote_request(self, request: CreateQuoteRequestRequest) -> MessageResponse:
        """UC-87 Gửi yêu cầu báo giá."""
        return CreateQuoteRequestService().handle(request)

    def list_quote_requests(self, request: QuoteRequestListRequest) -> QuoteRequestListResponse:
        """UC-88 / UC-89 Danh sách yêu cầu báo giá."""
        return ListQuoteRequestsService().handle(request)

    def update_quote_request(self, request: UpdateQuoteRequestRequest) -> MessageResponse:
        """UC-88 Nhận làm / dùng giá có sẵn / từ chối; UC-89 hủy yêu cầu."""
        return UpdateQuoteRequestService().handle(request)

    def get_costsheet_import(self, request: CostsheetImportRequest) -> CostsheetImportViewResponse:
        """UC-71 Xem so sánh với file Excel."""
        return GetCostsheetImportService().handle(request)

    # ---------- dyeing job order from the NGC Excel file (extension 2026-12-08, UC-97..UC-99) ----------
    def preview_dyeing_job_import(self, request: DyeingJobFileRequest) -> DyeingJobImportResponse:
        """UC-97 Kiểm tra file phiếu gia công nhuộm (chưa lưu)."""
        return PreviewDyeingJobImportService().handle(request)

    def create_dyeing_job_from_excel(self, request: DyeingJobFileRequest) -> DyeingJobImportResponse:
        """UC-98 Tạo phiếu gia công nhuộm từ file."""
        return CreateDyeingJobFromExcelService().handle(request)

    def get_dyeing_job_import(self, request: DyeingJobImportRequest) -> DyeingJobImportViewResponse:
        """UC-99 Xem so sánh với file Excel của phiếu gia công."""
        return GetDyeingJobImportService().handle(request)

    # ---------- e-mail (extension 2026-12-03, UC-90..UC-96) ----------
    def list_recipient_emails(self, request: EmptyRequest) -> RecipientListResponse:
        """UC-90 Email người nhận."""
        return ListRecipientEmailsService().handle(request)

    def save_recipient_email(self, request: SaveRecipientEmailRequest) -> MessageResponse:
        """UC-90 / UC-91 Lưu email của một người."""
        return SaveRecipientEmailService().handle(request)

    def delete_recipient_email(self, request: DeleteRecipientEmailRequest) -> MessageResponse:
        """UC-90 Xoá email."""
        return DeleteRecipientEmailService().handle(request)

    def get_my_email_settings(self, request: EmptyRequest) -> MyEmailSettingsResponse:
        """UC-91 Email của tôi."""
        return GetMyEmailSettingsService().handle(request)

    def save_my_email_settings(self, request: SaveMyEmailSettingsRequest) -> MessageResponse:
        """UC-91 Lưu email của tôi và các loại email nhận."""
        return SaveMyEmailSettingsService().handle(request)

    @scheduled(at="07:30", weekday=("mon", "tue", "wed", "thu", "fri"), title="Email Việc chờ tôi buổi sáng")
    def send_morning_tasks(self, request: EmptyRequest) -> MessageResponse:
        """UC-93 Email Việc chờ tôi buổi sáng (BR-154)."""
        return SendMorningTasksService().handle(request)

    def list_email_recipient_options(self, request: EmptyRequest) -> RecipientOptionsResponse:
        """UC-94 Người nhận của cửa sổ Gửi email."""
        return ListEmailRecipientOptionsService().handle(request)

    def send_manual_email(self, request: SendManualEmailRequest) -> MessageResponse:
        """UC-94 Gửi email."""
        return SendManualEmailService().handle(request)

    def list_email_log(self, request: EmailLogRequest) -> EmailLogResponse:
        """UC-95 Lịch sử email."""
        return ListEmailLogService().handle(request)

    def resend_email(self, request: ResendEmailRequest) -> MessageResponse:
        """UC-96 Gửi lại email."""
        return ResendEmailService().handle(request)

    # ---------- recipients of the revenue report (2026-12-28) ----------
    def list_report_recipients(self, request: EmptyRequest) -> ReportRecipientSettingsResponse:
        """UC-112 Người nhận báo cáo doanh thu của từng ngành (accounts change outside the app: not cached)."""
        return ListReportRecipientsService().handle(request)

    def save_report_recipients(self, request: SaveReportRecipientsRequest) -> MessageResponse:
        """UC-112 Lưu danh sách người nhận của một ngành."""
        return SaveReportRecipientsService().handle(request)

    def reset_report_recipients(self, request: ResetReportRecipientsRequest) -> MessageResponse:
        """UC-112 Dùng lại người nhận theo vai trò."""
        return ResetReportRecipientsService().handle(request)

    def get_report_recipients(self, request: RevenueReportRequest) -> ReportRecipientsResponse:
        """UC-113 Người nhận của lần gửi này (depends on the user: not cached)."""
        return GetReportRecipientsService().handle(request)

    def get_my_language(self, request: EmptyRequest) -> LanguageResponse:
        """UC-102 Ngôn ngữ đang chọn của tôi."""
        return GetMyLanguageService().handle(request)

    def set_my_language(self, request: SetLanguageRequest) -> LanguageResponse:
        """UC-102 Chọn ngôn ngữ Tiếng Việt / English."""
        return SetMyLanguageService().handle(request)

    @cached_query
    def get_translations(self, request: EmptyRequest) -> TranslationsResponse:
        """BR-182 Từ điển Việt - Anh."""
        return GetTranslationsService().handle(request)
