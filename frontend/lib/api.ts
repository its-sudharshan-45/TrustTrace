import { createClient } from "@/lib/supabase/client";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const REQUEST_TIMEOUT_MS = 15000;

export type DocumentStatus = "uploaded" | "processing" | "completed" | "failed";
export type MetadataStatus =
  | "not_extracted"
  | "processing"
  | "completed"
  | "failed";
export type ForensicsStatus =
  | "not_run"
  | "processing"
  | "completed"
  | "failed";
export type AnomalyStatus =
  | "not_run"
  | "processing"
  | "completed"
  | "failed";
export type AuthenticityStatus =
  | "not_calculated"
  | "processing"
  | "completed"
  | "failed";
export type ReportStatus =
  | "not_generated"
  | "pending"
  | "generating"
  | "completed"
  | "failed";
export type RiskLevel =
  | "Very Low Risk"
  | "Low Risk"
  | "Medium Risk"
  | "High Risk"
  | "Critical Risk";
export type SeverityLevel = "low" | "medium" | "high" | "critical";
export type AnalysisJobStatus =
  | "not_started"
  | "pending"
  | "processing"
  | "completed"
  | "failed";

export interface Document {
  id: string;
  user_id: string;
  file_name: string;
  file_type: string;
  file_size: number;
  storage_url: string;
  upload_date: string;
  status: DocumentStatus;
  ocr_page_count?: number | null;
  ocr_confidence?: number | null;
  ocr_progress?: number | null;
  metadata_status?: MetadataStatus | null;
  forensics_status?: ForensicsStatus | null;
  suspicious_region_count?: number | null;
  anomaly_status?: AnomalyStatus | null;
  anomaly_count?: number | null;
  severity_level?: SeverityLevel | null;
  authenticity_status?: AuthenticityStatus | null;
  final_score?: number | null;
  risk_level?: RiskLevel | null;
  verdict?: string | null;
  report_status?: ReportStatus | null;
  report_id?: string | null;
  pdf_url?: string | null;
  analysis_status?: AnalysisJobStatus | null;
  analysis_progress?: number | null;
  analysis_stage_label?: string | null;
}

export interface OcrStatus {
  status: DocumentStatus;
  job_id: string | null;
  progress_percentage: number;
  error_message: string | null;
}

export interface OcrResult {
  extracted_text: string;
  page_count: number;
  confidence_score: number;
  word_count: number;
  character_count: number;
  job_id: string | null;
  completed_at: string | null;
}

export interface ProcessOcrResponse {
  job_id: string;
  status: string;
}

export interface MetadataStatusResponse {
  status: MetadataStatus;
  metadata_id: string | null;
  metadata_type: "pdf" | "image" | null;
  error_message: string | null;
}

export interface MetadataResult {
  metadata_id: string;
  document_id: string;
  metadata_type: "pdf" | "image";
  metadata_status: MetadataStatus;
  metadata_json: Record<string, unknown>;
  general: Record<string, unknown>;
  extracted_at: string | null;
  error_message: string | null;
}

export interface ExtractMetadataResponse {
  metadata_id: string;
  status: MetadataStatus;
}

export interface ForensicsStatusResponse {
  status: ForensicsStatus;
  job_id: string | null;
  progress: number;
  error_message: string | null;
}

export interface SuspiciousRegion {
  x: number;
  y: number;
  width: number;
  height: number;
  detection_reason: string;
  page_number?: number | null;
}

export interface ForensicsResult {
  result_id: string;
  job_id: string;
  document_id: string;
  ela_score: number;
  noise_score: number;
  compression_score: number;
  quality_score: number;
  suspicious_region_count: number;
  suspicious_regions: SuspiciousRegion[];
  ela_image_url: string | null;
  ela_image_path: string | null;
  forensic_json: Record<string, unknown>;
  completed_at: string | null;
}

export interface RunForensicsResponse {
  job_id: string;
  status: ForensicsStatus;
}

export interface AnomalyStatusResponse {
  status: AnomalyStatus;
  job_id: string | null;
  progress: number;
  error_message: string | null;
}

export interface AnomalyFinding {
  anomaly_type: string;
  severity: SeverityLevel;
  explanation: string;
  details: Record<string, unknown>;
}

export interface AnomalyResult {
  result_id: string;
  job_id: string;
  document_id: string;
  anomaly_score: number;
  severity_level: SeverityLevel;
  anomaly_count: number;
  findings: AnomalyFinding[];
  anomalies_json: Record<string, unknown>;
  completed_at: string | null;
}

export interface RunAnomalyAnalysisResponse {
  job_id: string;
  status: AnomalyStatus;
}

export interface AuthenticityStatusResponse {
  status: AuthenticityStatus;
  job_id: string | null;
  progress: number;
  error_message: string | null;
}

export interface ScoreDeduction {
  reason: string;
  evidence_source: string;
  severity: string;
  impact_on_score: number;
}

export interface AuthenticityResult {
  result_id: string;
  job_id: string;
  document_id: string;
  final_score: number;
  risk_level: RiskLevel;
  verdict: string;
  ocr_score: number;
  metadata_score: number;
  forensic_score: number;
  anomaly_score: number;
  key_findings: string[];
  deductions: ScoreDeduction[];
  findings_json: Record<string, unknown>;
  completed_at: string | null;
}

export interface CalculateAuthenticityResponse {
  job_id: string;
  status: AuthenticityStatus;
}

export interface GenerateReportResponse {
  job_id: string;
  report_id: string;
  status: ReportStatus;
}

export interface ReportStatusResponse {
  status: ReportStatus;
  report_id: string | null;
  job_id: string | null;
  error_message: string | null;
}

export interface ReportResponse {
  id: string;
  report_id: string;
  document_id: string;
  status: ReportStatus;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  report_json: Record<string, any>;
  pdf_url: string | null;
  created_at: string;
  completed_at: string | null;
  error_message: string | null;
}

export interface DocumentStats {
  total_documents: number;
  uploaded_today: number;
  processing_count: number;
  completed_count: number;
}

export interface DocumentListResponse {
  documents: Document[];
  stats: DocumentStats;
}

export const EMPTY_DOCUMENT_LIST: DocumentListResponse = {
  documents: [],
  stats: {
    total_documents: 0,
    uploaded_today: 0,
    processing_count: 0,
    completed_count: 0,
  },
};

async function getAccessToken(): Promise<string> {
  const supabase = createClient();

  const {
    data: { user },
    error: userError,
  } = await supabase.auth.getUser();

  if (userError || !user) {
    throw new Error("Not authenticated. Please sign in again.");
  }

  const {
    data: { session },
  } = await supabase.auth.getSession();

  if (!session?.access_token) {
    throw new Error("Session expired. Please sign in again.");
  }

  return session.access_token;
}

async function fetchWithTimeout(
  input: RequestInfo | URL,
  init?: RequestInit
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("Request timed out. Is the backend running on port 8000?");
    }
    throw new Error("Unable to reach the API. Make sure the backend server is running.");
  } finally {
    clearTimeout(timeoutId);
  }
}

async function getAuthHeaders(): Promise<HeadersInit> {
  const token = await getAccessToken();
  return { Authorization: `Bearer ${token}` };
}

export async function fetchDocuments(): Promise<DocumentListResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(`${API_URL}/documents`, { headers });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch documents");
  }

  return res.json();
}

export async function fetchDocument(id: string): Promise<Document> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(`${API_URL}/documents/${id}`, { headers });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch document");
  }

  return res.json();
}

export async function processOcr(documentId: string): Promise<ProcessOcrResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/process-ocr`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to start OCR processing");
  }

  return res.json();
}

export async function fetchOcrStatus(documentId: string): Promise<OcrStatus> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/ocr-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch OCR status");
  }

  return res.json();
}

export async function extractMetadata(
  documentId: string
): Promise<ExtractMetadataResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/extract-metadata`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to start metadata extraction");
  }

  return res.json();
}

export async function fetchMetadataStatus(
  documentId: string
): Promise<MetadataStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/metadata-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch metadata status");
  }

  return res.json();
}

export async function fetchMetadata(
  documentId: string
): Promise<MetadataResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/metadata`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch metadata");
  }

  return res.json();
}

export async function runForensics(
  documentId: string
): Promise<RunForensicsResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/run-forensics`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to start forensic analysis");
  }

  return res.json();
}

export async function fetchForensicsStatus(
  documentId: string
): Promise<ForensicsStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/forensics-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch forensics status");
  }

  return res.json();
}

export async function fetchForensics(
  documentId: string
): Promise<ForensicsResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/forensics`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch forensic results");
  }

  return res.json();
}

export async function runAnomalyAnalysis(
  documentId: string
): Promise<RunAnomalyAnalysisResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/run-anomaly-analysis`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to start anomaly analysis");
  }

  return res.json();
}

export async function fetchAnomalyStatus(
  documentId: string
): Promise<AnomalyStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/anomaly-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch anomaly status");
  }

  return res.json();
}

export async function fetchAnomalies(
  documentId: string
): Promise<AnomalyResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/anomalies`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch anomaly results");
  }

  return res.json();
}

export async function calculateAuthenticity(
  documentId: string
): Promise<CalculateAuthenticityResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/calculate-authenticity`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to calculate authenticity");
  }

  return res.json();
}

export async function fetchAuthenticityStatus(
  documentId: string
): Promise<AuthenticityStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/authenticity-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch authenticity status");
  }

  return res.json();
}

export async function fetchAuthenticity(
  documentId: string
): Promise<AuthenticityResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/authenticity`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch authenticity results");
  }

  return res.json();
}

export async function generateReport(
  documentId: string
): Promise<GenerateReportResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/generate-report`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to generate report");
  }

  return res.json();
}

export async function fetchReportStatus(
  documentId: string
): Promise<ReportStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/report-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch report status");
  }

  return res.json();
}

export async function fetchReport(
  documentId: string
): Promise<ReportResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/report`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch report");
  }

  return res.json();
}

export interface StartAnalysisResponse {
  job_id: string;
  status: AnalysisJobStatus;
  message: string;
}

export interface AnalysisStatusResponse {
  job_id: string | null;
  status: AnalysisJobStatus;
  current_stage: string | null;
  current_stage_label: string | null;
  progress_percentage: number;
  estimated_completion_seconds: number | null;
  error_message: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface VerificationResult {
  authenticity_score: number | null;
  risk_level: RiskLevel | null;
  verdict: string | null;
  ocr: {
    confidence: number | null;
    pages_analyzed: number;
    word_count: number;
  };
  metadata: {
    metadata_type: string | null;
    key_findings: string[];
    has_suspicious_fields: boolean;
  };
  forensics: {
    ela_score: number | null;
    suspicious_region_count: number;
    overall_risk: string | null;
  };
  anomalies: {
    anomaly_count: number;
    severity_level: SeverityLevel | null;
    top_findings: string[];
  };
  report: {
    report_id: string | null;
    generated_at: string | null;
    pdf_url: string | null;
    status: string;
  };
  analysis_completed_at: string | null;
  report_json: Record<string, unknown> | null;
}

export async function analyzeDocument(
  documentId: string,
  forceReanalysis = false
): Promise<StartAnalysisResponse> {
  const headers = await getAuthHeaders();
  const query = forceReanalysis ? "?force_reanalysis=true" : "";
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/analyze${query}`,
    { method: "POST", headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to start analysis");
  }

  return res.json();
}

export async function fetchAnalysisStatus(
  documentId: string
): Promise<AnalysisStatusResponse> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/analysis-status`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch analysis status");
  }

  return res.json();
}

export async function fetchVerificationResult(
  documentId: string
): Promise<VerificationResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/verification-result`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch verification result");
  }

  return res.json();
}

export async function fetchOcrResults(documentId: string): Promise<OcrResult> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(
    `${API_URL}/documents/${documentId}/ocr`,
    { headers }
  );

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to fetch OCR results");
  }

  return res.json();
}

export async function deleteDocument(id: string): Promise<void> {
  const headers = await getAuthHeaders();
  const res = await fetchWithTimeout(`${API_URL}/documents/${id}`, {
    method: "DELETE",
    headers,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || "Failed to delete document");
  }
}

export async function uploadDocument(
  file: File,
  onProgress?: (progress: number) => void
): Promise<Document> {
  const token = await getAccessToken();
  const formData = new FormData();
  formData.append("file", file);

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_URL}/documents/upload`);
    xhr.setRequestHeader("Authorization", `Bearer ${token}`);
    xhr.timeout = REQUEST_TIMEOUT_MS;

    xhr.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    });

    xhr.addEventListener("load", () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText));
      } else {
        try {
          const error = JSON.parse(xhr.responseText);
          reject(new Error(error.detail || "Upload failed"));
        } catch {
          reject(new Error("Upload failed"));
        }
      }
    });

    xhr.addEventListener("error", () =>
      reject(new Error("Network error. Is the backend running?"))
    );
    xhr.addEventListener("timeout", () =>
      reject(new Error("Upload timed out. Please try again."))
    );
    xhr.send(formData);
  });
}

export const ALLOWED_TYPES = [
  "application/pdf",
  "image/png",
  "image/jpeg",
];
export const ALLOWED_EXTENSIONS = [".pdf", ".png", ".jpg", ".jpeg"];
export const MAX_FILE_SIZE = 25 * 1024 * 1024;

export function validateFile(file: File): string | null {
  const ext = "." + file.name.split(".").pop()?.toLowerCase();
  if (!ALLOWED_EXTENSIONS.includes(ext || "")) {
    return "Unsupported format. Allowed: PDF, PNG, JPG, JPEG";
  }
  if (!ALLOWED_TYPES.includes(file.type) && file.type !== "") {
    return "Unsupported file type. Allowed: PDF, PNG, JPG, JPEG";
  }
  if (file.size > MAX_FILE_SIZE) {
    return "File exceeds maximum size of 25 MB";
  }
  if (file.size === 0) {
    return "File is empty";
  }
  return null;
}
