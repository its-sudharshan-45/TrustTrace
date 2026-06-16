from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile, status

from app.dependencies import get_current_user
from app.schemas.document import DocumentListResponse, DocumentResponse
from app.schemas.metadata_api import (
    ExtractMetadataResponse,
    MetadataResponse,
    MetadataStatusResponse,
)
from app.schemas.authenticity_api import (
    AuthenticityResultResponse,
    AuthenticityStatusResponse,
    CalculateAuthenticityResponse,
)
from app.schemas.anomaly_api import (
    AnomalyResultResponse,
    AnomalyStatusResponse,
    RunAnomalyAnalysisResponse,
)
from app.schemas.forensic_api import (
    ForensicsResultResponse,
    ForensicsStatusResponse,
    RunForensicsResponse,
)
from app.schemas.ocr_api import OcrResultResponse, OcrStatusResponse, ProcessOcrResponse
from app.schemas.report_api import (
    GenerateReportResponse,
    ReportResponse,
    ReportStatusResponse,
)
from app.schemas.analysis_api import (
    AnalysisStatusResponse,
    StartAnalysisResponse,
    VerificationResultResponse,
)
from app.services.analysis_pipeline import (
    create_analysis_job,
    get_analysis_status,
    get_verification_result,
    run_analysis_pipeline,
)
from app.services.document_service import (
    delete_document,
    get_document,
    list_documents,
    upload_document,
)
from app.services.metadata_job_service import (
    create_metadata_job,
    get_metadata,
    get_metadata_status,
    run_metadata_extraction,
)
from app.services.authenticity_job_service import (
    create_authenticity_job,
    get_authenticity_results,
    get_authenticity_status,
    run_authenticity_job,
)
from app.services.anomaly_job_service import (
    create_anomaly_job,
    get_anomaly_results,
    get_anomaly_status,
    run_anomaly_job,
)
from app.services.forensic_job_service import (
    create_forensic_job,
    get_forensics_results,
    get_forensics_status,
    run_forensic_job,
)
from app.services.ocr_job_service import (
    create_ocr_job,
    get_ocr_results,
    get_ocr_status,
    run_ocr_job,
)
from app.services.report_job_service import (
    create_report_job,
    get_report,
    get_report_status,
    run_report_job,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload(
    user_id: Annotated[str, Depends(get_current_user)],
    file: UploadFile = File(...),
) -> DocumentResponse:
    return await upload_document(user_id, file)


@router.get("", response_model=DocumentListResponse)
def get_documents(
    user_id: Annotated[str, Depends(get_current_user)],
) -> DocumentListResponse:
    return list_documents(user_id)


@router.post("/{document_id}/process-ocr", response_model=ProcessOcrResponse)
def process_ocr(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ProcessOcrResponse:
    job = create_ocr_job(document_id, user_id)
    background_tasks.add_task(run_ocr_job, job.job_id, document_id, user_id)
    return job


@router.get("/{document_id}/ocr", response_model=OcrResultResponse)
def get_document_ocr(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> OcrResultResponse:
    return get_ocr_results(document_id, user_id)


@router.get("/{document_id}/ocr-status", response_model=OcrStatusResponse)
def get_document_ocr_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> OcrStatusResponse:
    return get_ocr_status(document_id, user_id)


@router.post("/{document_id}/extract-metadata", response_model=ExtractMetadataResponse)
def extract_metadata(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ExtractMetadataResponse:
    job = create_metadata_job(document_id, user_id)
    background_tasks.add_task(run_metadata_extraction, document_id, user_id)
    return job


@router.get("/{document_id}/metadata", response_model=MetadataResponse)
def get_document_metadata(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> MetadataResponse:
    return get_metadata(document_id, user_id)


@router.get("/{document_id}/metadata-status", response_model=MetadataStatusResponse)
def get_document_metadata_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> MetadataStatusResponse:
    return get_metadata_status(document_id, user_id)


@router.post("/{document_id}/run-forensics", response_model=RunForensicsResponse)
def run_forensics(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> RunForensicsResponse:
    job = create_forensic_job(document_id, user_id)
    background_tasks.add_task(run_forensic_job, job.job_id, document_id, user_id)
    return job


@router.get("/{document_id}/forensics", response_model=ForensicsResultResponse)
def get_document_forensics(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ForensicsResultResponse:
    return get_forensics_results(document_id, user_id)


@router.get("/{document_id}/forensics-status", response_model=ForensicsStatusResponse)
def get_document_forensics_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ForensicsStatusResponse:
    return get_forensics_status(document_id, user_id)


@router.post(
    "/{document_id}/run-anomaly-analysis",
    response_model=RunAnomalyAnalysisResponse,
)
def run_anomaly_analysis_endpoint(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> RunAnomalyAnalysisResponse:
    job = create_anomaly_job(document_id, user_id)
    background_tasks.add_task(run_anomaly_job, job.job_id, document_id, user_id)
    return job


@router.get("/{document_id}/anomalies", response_model=AnomalyResultResponse)
def get_document_anomalies(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> AnomalyResultResponse:
    return get_anomaly_results(document_id, user_id)


@router.get("/{document_id}/anomaly-status", response_model=AnomalyStatusResponse)
def get_document_anomaly_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> AnomalyStatusResponse:
    return get_anomaly_status(document_id, user_id)


@router.post(
    "/{document_id}/calculate-authenticity",
    response_model=CalculateAuthenticityResponse,
)
def calculate_authenticity_endpoint(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> CalculateAuthenticityResponse:
    job = create_authenticity_job(document_id, user_id)
    background_tasks.add_task(run_authenticity_job, job.job_id, document_id, user_id)
    return job


@router.get("/{document_id}/authenticity", response_model=AuthenticityResultResponse)
def get_document_authenticity(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> AuthenticityResultResponse:
    return get_authenticity_results(document_id, user_id)


@router.get(
    "/{document_id}/authenticity-status",
    response_model=AuthenticityStatusResponse,
)
def get_document_authenticity_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> AuthenticityStatusResponse:
    return get_authenticity_status(document_id, user_id)


@router.post(
    "/{document_id}/generate-report",
    response_model=GenerateReportResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def generate_report_endpoint(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
) -> GenerateReportResponse:
    job = create_report_job(document_id, user_id)
    background_tasks.add_task(run_report_job, job.job_id, document_id, user_id)
    return job


@router.get("/{document_id}/report-status", response_model=ReportStatusResponse)
def get_document_report_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ReportStatusResponse:
    return get_report_status(document_id, user_id)


@router.get("/{document_id}/report", response_model=ReportResponse)
def get_document_report(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> ReportResponse:
    return get_report(document_id, user_id)


@router.post(
    "/{document_id}/analyze",
    response_model=StartAnalysisResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def analyze_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_user)],
    force_reanalysis: bool = Query(False, alias="force_reanalysis"),
) -> StartAnalysisResponse:
    job = create_analysis_job(document_id, user_id, force_reanalysis=force_reanalysis)
    background_tasks.add_task(
        run_analysis_pipeline,
        job.job_id,
        document_id,
        user_id,
        force_reanalysis=force_reanalysis,
    )
    return job


@router.get(
    "/{document_id}/analysis-status",
    response_model=AnalysisStatusResponse,
)
def get_document_analysis_status(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> AnalysisStatusResponse:
    return get_analysis_status(document_id, user_id)


@router.get(
    "/{document_id}/verification-result",
    response_model=VerificationResultResponse,
)
def get_document_verification_result(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> VerificationResultResponse:
    return get_verification_result(document_id, user_id)


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_by_id(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> DocumentResponse:
    return get_document(user_id, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_document(
    document_id: str,
    user_id: Annotated[str, Depends(get_current_user)],
) -> None:
    delete_document(user_id, document_id)
