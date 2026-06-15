"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  Download,
  ExternalLink,
  FileSearch,
  FileText,
  Fingerprint,
  Loader2,
  ScanText,
  ShieldAlert,
  ShieldCheck,
  ClipboardList,
  AlertTriangle,
} from "lucide-react";
import { toast } from "sonner";
import {
  calculateAuthenticity,
  extractMetadata,
  fetchAnomalies,
  fetchAnomalyStatus,
  fetchAuthenticity,
  fetchAuthenticityStatus,
  fetchDocument,
  fetchForensics,
  fetchForensicsStatus,
  fetchMetadata,
  fetchMetadataStatus,
  fetchOcrResults,
  fetchOcrStatus,
  fetchReport,
  fetchReportStatus,
  generateReport,
  processOcr,
  runAnomalyAnalysis,
  runForensics,
  type AnomalyResult,
  type AnomalyStatusResponse,
  type AuthenticityResult,
  type AuthenticityStatusResponse,
  type Document,
  type ForensicsResult,
  type ForensicsStatusResponse,
  type MetadataResult,
  type MetadataStatusResponse,
  type OcrResult,
  type OcrStatus,
  type ReportResponse,
  type ReportStatusResponse,
  type RiskLevel,
  type SeverityLevel,
} from "@/lib/api";
import { Navbar } from "@/components/layout/navbar";
import { ElaPreview } from "@/components/documents/ela-preview";
import { MetadataViewer } from "@/components/documents/metadata-viewer";
import { OcrResultsViewer } from "@/components/documents/ocr-results-viewer";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { formatDate, formatFileSize } from "@/lib/utils";

const statusVariant: Record<
  Document["status"],
  "info" | "warning" | "success" | "destructive"
> = {
  uploaded: "info",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const metadataStatusVariant: Record<
  NonNullable<Document["metadata_status"]>,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_extracted: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const metadataStatusLabel: Record<
  NonNullable<Document["metadata_status"]>,
  string
> = {
  not_extracted: "Not Extracted",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const forensicsStatusVariant: Record<
  NonNullable<Document["forensics_status"]>,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_run: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const forensicsStatusLabel: Record<
  NonNullable<Document["forensics_status"]>,
  string
> = {
  not_run: "Not Run",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const anomalyStatusVariant: Record<
  NonNullable<Document["anomaly_status"]>,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_run: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const anomalyStatusLabel: Record<
  NonNullable<Document["anomaly_status"]>,
  string
> = {
  not_run: "Not Run",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const severityVariant: Record<
  SeverityLevel,
  "secondary" | "warning" | "destructive" | "info"
> = {
  low: "secondary",
  medium: "warning",
  high: "destructive",
  critical: "destructive",
};

const severityLabel: Record<SeverityLevel, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
  critical: "Critical",
};

const riskVariant: Record<
  RiskLevel,
  "success" | "info" | "warning" | "destructive"
> = {
  "Very Low Risk": "success",
  "Low Risk": "success",
  "Medium Risk": "warning",
  "High Risk": "destructive",
  "Critical Risk": "destructive",
};

function scoreTextColor(score: number): string {
  if (score >= 80) return "text-emerald-600 dark:text-emerald-400";
  if (score >= 60) return "text-amber-600 dark:text-amber-400";
  return "text-destructive";
}

function formatScore(score: number): string {
  return `${(score * 100).toFixed(1)}%`;
}

function MetadataField({
  label,
  value,
}: {
  label: string;
  value: unknown;
}) {
  const display =
    value === null || value === undefined || value === ""
      ? "—"
      : typeof value === "object"
        ? JSON.stringify(value)
        : String(value);

  return (
    <div className="flex justify-between gap-4 text-sm">
      <span className="shrink-0 text-muted-foreground">{label}</span>
      <span className="text-right font-medium break-all">{display}</span>
    </div>
  );
}

export default function DocumentDetailsPage() {
  const params = useParams();
  const router = useRouter();
  const documentId = params.id as string;

  const [document, setDocument] = useState<Document | null>(null);
  const [ocrStatus, setOcrStatus] = useState<OcrStatus | null>(null);
  const [ocrResult, setOcrResult] = useState<OcrResult | null>(null);
  const [metadataStatus, setMetadataStatus] =
    useState<MetadataStatusResponse | null>(null);
  const [metadataResult, setMetadataResult] = useState<MetadataResult | null>(
    null
  );
  const [forensicsStatus, setForensicsStatus] =
    useState<ForensicsStatusResponse | null>(null);
  const [forensicsResult, setForensicsResult] =
    useState<ForensicsResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);
  const [extractingMetadata, setExtractingMetadata] = useState(false);
  const [runningForensics, setRunningForensics] = useState(false);
  const [anomalyStatus, setAnomalyStatus] =
    useState<AnomalyStatusResponse | null>(null);
  const [anomalyResult, setAnomalyResult] = useState<AnomalyResult | null>(
    null
  );
  const [runningAnomaly, setRunningAnomaly] = useState(false);
  const [authenticityStatus, setAuthenticityStatus] =
    useState<AuthenticityStatusResponse | null>(null);
  const [authenticityResult, setAuthenticityResult] =
    useState<AuthenticityResult | null>(null);
  const [calculatingAuthenticity, setCalculatingAuthenticity] = useState(false);
  const [reportStatus, setReportStatus] =
    useState<ReportStatusResponse | null>(null);
  const [reportResult, setReportResult] = useState<ReportResponse | null>(null);
  const [generatingReport, setGeneratingReport] = useState(false);

  const loadMetadata = useCallback(async () => {
    const status = await fetchMetadataStatus(documentId);
    setMetadataStatus(status);

    if (status.status === "completed") {
      const metadata = await fetchMetadata(documentId);
      setMetadataResult(metadata);
    } else {
      setMetadataResult(null);
    }
  }, [documentId]);

  const loadForensics = useCallback(async () => {
    const status = await fetchForensicsStatus(documentId);
    setForensicsStatus(status);

    if (status.status === "completed") {
      const results = await fetchForensics(documentId);
      setForensicsResult(results);
    } else {
      setForensicsResult(null);
    }
  }, [documentId]);

  const loadAnomalies = useCallback(async () => {
    const status = await fetchAnomalyStatus(documentId);
    setAnomalyStatus(status);

    if (status.status === "completed") {
      const results = await fetchAnomalies(documentId);
      setAnomalyResult(results);
    } else {
      setAnomalyResult(null);
    }
  }, [documentId]);

  const loadAuthenticity = useCallback(async () => {
    const status = await fetchAuthenticityStatus(documentId);
    setAuthenticityStatus(status);

    if (status.status === "completed") {
      const results = await fetchAuthenticity(documentId);
      setAuthenticityResult(results);
    } else {
      setAuthenticityResult(null);
    }
  }, [documentId]);

  const loadReport = useCallback(async () => {
    try {
      const status = await fetchReportStatus(documentId);
      setReportStatus(status);

      if (status.status === "completed") {
        const result = await fetchReport(documentId);
        setReportResult(result);
      } else {
        setReportResult(null);
      }
    } catch {
      // Non-fatal — report may not exist yet
    }
  }, [documentId]);

  const loadData = useCallback(async () => {
    try {
      const [doc, status] = await Promise.all([
        fetchDocument(documentId),
        fetchOcrStatus(documentId),
      ]);
      setDocument(doc);
      setOcrStatus(status);

      if (status.status === "completed") {
        const results = await fetchOcrResults(documentId);
        setOcrResult(results);
      } else {
        setOcrResult(null);
      }

      await loadMetadata();
      await loadForensics();
      await loadAnomalies();
      await loadAuthenticity();
      await loadReport();
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to load document"
      );
    } finally {
      setLoading(false);
    }
  }, [documentId, loadMetadata, loadForensics, loadAnomalies, loadAuthenticity]);

  useEffect(() => {
    let cancelled = false;

    void (async () => {
      try {
        const [doc, status] = await Promise.all([
          fetchDocument(documentId),
          fetchOcrStatus(documentId),
        ]);
        if (cancelled) return;

        setDocument(doc);
        setOcrStatus(status);

        if (status.status === "completed") {
          const results = await fetchOcrResults(documentId);
          if (!cancelled) setOcrResult(results);
        } else {
          setOcrResult(null);
        }

        if (cancelled) return;
        await loadMetadata();
        if (cancelled) return;
        await loadForensics();
        if (cancelled) return;
        await loadAnomalies();
        if (cancelled) return;
        await loadAuthenticity();
        if (cancelled) return;
        await loadReport();
      } catch (error) {
        if (!cancelled) {
          toast.error(
            error instanceof Error ? error.message : "Failed to load document"
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [
    documentId,
    loadMetadata,
    loadForensics,
    loadAnomalies,
    loadAuthenticity,
    loadReport,
  ]);

  useEffect(() => {
    if (!ocrStatus || ocrStatus.status !== "processing") return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchOcrStatus(documentId);
        setOcrStatus(status);
        if (status.status === "completed") {
          const results = await fetchOcrResults(documentId);
          setOcrResult(results);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          await loadMetadata();
          toast.success("OCR processing completed");
        } else if (status.status === "failed") {
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.error(status.error_message || "OCR processing failed");
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [ocrStatus?.status, documentId, loadMetadata]);

  useEffect(() => {
    if (!metadataStatus || metadataStatus.status !== "processing") return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchMetadataStatus(documentId);
        setMetadataStatus(status);
        if (status.status === "completed") {
          const metadata = await fetchMetadata(documentId);
          setMetadataResult(metadata);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.success("Metadata extraction completed");
        } else if (status.status === "failed") {
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.error(status.error_message || "Metadata extraction failed");
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [metadataStatus?.status, documentId]);

  useEffect(() => {
    if (!forensicsStatus || forensicsStatus.status !== "processing") return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchForensicsStatus(documentId);
        setForensicsStatus(status);
        if (status.status === "completed") {
          const results = await fetchForensics(documentId);
          setForensicsResult(results);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          await loadAnomalies();
          toast.success("Forensic analysis completed");
        } else if (status.status === "failed") {
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.error(status.error_message || "Forensic analysis failed");
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [forensicsStatus?.status, documentId, loadAnomalies]);

  useEffect(() => {
    if (!anomalyStatus || anomalyStatus.status !== "processing") return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchAnomalyStatus(documentId);
        setAnomalyStatus(status);
        if (status.status === "completed") {
          const results = await fetchAnomalies(documentId);
          setAnomalyResult(results);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          await loadAuthenticity();
          toast.success("Anomaly analysis completed");
        } else if (status.status === "failed") {
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.error(status.error_message || "Anomaly analysis failed");
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [anomalyStatus?.status, documentId]);

  useEffect(() => {
    if (!authenticityStatus || authenticityStatus.status !== "processing") return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchAuthenticityStatus(documentId);
        setAuthenticityStatus(status);
        if (status.status === "completed") {
          const results = await fetchAuthenticity(documentId);
          setAuthenticityResult(results);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          await loadReport();
          toast.success("Authenticity assessment completed");
        } else if (status.status === "failed") {
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.error(
            status.error_message || "Authenticity calculation failed"
          );
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [authenticityStatus?.status, documentId, loadReport]);

  // Poll while report is generating
  useEffect(() => {
    if (
      !reportStatus ||
      (reportStatus.status !== "generating" && reportStatus.status !== "pending")
    )
      return;

    const interval = setInterval(async () => {
      try {
        const status = await fetchReportStatus(documentId);
        setReportStatus(status);
        if (status.status === "completed") {
          const result = await fetchReport(documentId);
          setReportResult(result);
          const doc = await fetchDocument(documentId);
          setDocument(doc);
          toast.success("Verification report is ready!");
        } else if (status.status === "failed") {
          toast.error(status.error_message || "Report generation failed");
        }
      } catch {
        // polling errors are non-fatal
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [reportStatus?.status, documentId]);

  const handleProcessOcr = async () => {
    setProcessing(true);
    try {
      await processOcr(documentId);
      toast.success("OCR processing started");
      await loadData();
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to start OCR"
      );
    } finally {
      setProcessing(false);
    }
  };

  const handleExtractMetadata = async () => {
    setExtractingMetadata(true);
    try {
      await extractMetadata(documentId);
      toast.success("Metadata extraction started");
      await loadMetadata();
      const doc = await fetchDocument(documentId);
      setDocument(doc);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to extract metadata"
      );
    } finally {
      setExtractingMetadata(false);
    }
  };

  const handleRunForensics = async () => {
    setRunningForensics(true);
    try {
      await runForensics(documentId);
      toast.success("Forensic analysis started");
      await loadForensics();
      const doc = await fetchDocument(documentId);
      setDocument(doc);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to start forensics"
      );
    } finally {
      setRunningForensics(false);
    }
  };

  const handleRunAnomaly = async () => {
    setRunningAnomaly(true);
    try {
      await runAnomalyAnalysis(documentId);
      toast.success("Anomaly analysis started");
      await loadAnomalies();
      const doc = await fetchDocument(documentId);
      setDocument(doc);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to start anomaly analysis"
      );
    } finally {
      setRunningAnomaly(false);
    }
  };

  const handleCalculateAuthenticity = async () => {
    setCalculatingAuthenticity(true);
    try {
      await calculateAuthenticity(documentId);
      toast.success("Authenticity calculation started");
      await loadAuthenticity();
      const doc = await fetchDocument(documentId);
      setDocument(doc);
    } catch (error) {
      toast.error(
        error instanceof Error
          ? error.message
          : "Failed to calculate authenticity"
      );
    } finally {
      setCalculatingAuthenticity(false);
    }
  };

  const handleGenerateReport = async () => {
    setGeneratingReport(true);
    try {
      await generateReport(documentId);
      toast.success("Report generation started — this may take a moment");
      await loadReport();
      const doc = await fetchDocument(documentId);
      setDocument(doc);
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to generate report"
      );
    } finally {
      setGeneratingReport(false);
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-screen flex-col">
        <Navbar showNav />
        <main className="container mx-auto flex-1 px-4 py-8">
          <Skeleton className="mb-6 h-8 w-48" />
          <div className="grid gap-6 lg:grid-cols-2">
            <Skeleton className="h-48 rounded-xl" />
            <Skeleton className="h-48 rounded-xl" />
          </div>
          <Skeleton className="mt-6 h-64 rounded-xl" />
        </main>
      </div>
    );
  }

  if (!document) {
    return (
      <div className="flex min-h-screen flex-col">
        <Navbar showNav />
        <main className="container mx-auto flex-1 px-4 py-8 text-center">
          <p className="text-lg text-muted-foreground">Document not found</p>
          <Button variant="link" onClick={() => router.push("/dashboard")}>
            Back to Dashboard
          </Button>
        </main>
      </div>
    );
  }

  const showProcessButton =
    document.status === "uploaded" || document.status === "failed";
  const isProcessing = document.status === "processing";
  const metaStatus = document.metadata_status ?? "not_extracted";
  const showExtractMetadataButton =
    metaStatus === "not_extracted" || metaStatus === "failed";
  const isMetadataProcessing = metaStatus === "processing";
  const forensicsStatusValue = document.forensics_status ?? "not_run";
  const showForensicsButton =
    forensicsStatusValue === "not_run" || forensicsStatusValue === "failed";
  const isForensicsProcessing = forensicsStatusValue === "processing";
  const anomalyStatusValue = document.anomaly_status ?? "not_run";
  const showAnomalyButton =
    (anomalyStatusValue === "not_run" || anomalyStatusValue === "failed") &&
    forensicsStatusValue === "completed";
  const isAnomalyProcessing = anomalyStatusValue === "processing";
  const authenticityStatusValue =
    document.authenticity_status ?? "not_calculated";
  const showAuthenticityButton =
    (authenticityStatusValue === "not_calculated" ||
      authenticityStatusValue === "failed") &&
    anomalyStatusValue === "completed";
  const isAuthenticityProcessing = authenticityStatusValue === "processing";

  const general = metadataResult?.general ?? {};
  const fields =
    (metadataResult?.metadata_json?.fields as Record<string, unknown>) ?? {};
  const isPdf = metadataResult?.metadata_type === "pdf";

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar showNav />

      <main className="container mx-auto flex-1 px-4 py-8">
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="icon" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
              </Link>
            </Button>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">
                {document.file_name}
              </h1>
              <p className="text-sm text-muted-foreground">Document Details</p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            {showProcessButton && (
              <Button
                onClick={handleProcessOcr}
                disabled={processing || isProcessing}
              >
                {processing || isProcessing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ScanText className="h-4 w-4" />
                )}
                Process OCR
              </Button>
            )}
            {showExtractMetadataButton && (
              <Button
                variant="secondary"
                onClick={handleExtractMetadata}
                disabled={extractingMetadata || isMetadataProcessing}
              >
                {extractingMetadata || isMetadataProcessing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <FileSearch className="h-4 w-4" />
                )}
                Extract Metadata
              </Button>
            )}
            {showForensicsButton && (
              <Button
                variant="secondary"
                onClick={handleRunForensics}
                disabled={runningForensics || isForensicsProcessing}
              >
                {runningForensics || isForensicsProcessing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Fingerprint className="h-4 w-4" />
                )}
                Run Forensic Analysis
              </Button>
            )}
            {showAnomalyButton && (
              <Button
                variant="secondary"
                onClick={handleRunAnomaly}
                disabled={runningAnomaly || isAnomalyProcessing}
              >
                {runningAnomaly || isAnomalyProcessing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ShieldAlert className="h-4 w-4" />
                )}
                Run Anomaly Analysis
              </Button>
            )}
            {showAuthenticityButton && (
              <Button
                variant="secondary"
                onClick={handleCalculateAuthenticity}
                disabled={calculatingAuthenticity || isAuthenticityProcessing}
              >
                {calculatingAuthenticity || isAuthenticityProcessing ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ShieldCheck className="h-4 w-4" />
                )}
                Calculate Authenticity
              </Button>
            )}
            {document.storage_url && (
              <Button variant="outline" asChild>
                <a
                  href={document.storage_url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <ExternalLink className="h-4 w-4" />
                  View File
                </a>
              </Button>
            )}
          </div>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="border-border/50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-lg">
                <FileText className="h-5 w-5" />
                Document Information
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Name</span>
                <span className="font-medium">{document.file_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Type</span>
                <span>{document.file_type.split("/").pop()?.toUpperCase()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Upload Date</span>
                <span>{formatDate(document.upload_date)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">File Size</span>
                <span>{formatFileSize(document.file_size)}</span>
              </div>
            </CardContent>
          </Card>

          <Card className="border-border/50">
            <CardHeader>
              <CardTitle className="text-lg">OCR Status</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-sm text-muted-foreground">Status</span>
                <Badge variant={statusVariant[document.status]}>
                  {document.status}
                </Badge>
              </div>
              {isProcessing && ocrStatus && (
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Progress</span>
                    <span>{ocrStatus.progress_percentage}%</span>
                  </div>
                  <Progress value={ocrStatus.progress_percentage} />
                </div>
              )}
              {document.status === "failed" && ocrStatus?.error_message && (
                <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                  {ocrStatus.error_message}
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {ocrResult && (
          <Card className="mt-6 border-border/50">
            <CardHeader>
              <CardTitle className="text-lg">OCR Metrics</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div className="rounded-lg bg-muted/30 p-4 text-center">
                  <p className="text-2xl font-bold">
                    {(ocrResult.confidence_score * 100).toFixed(1)}%
                  </p>
                  <p className="text-xs text-muted-foreground">Confidence</p>
                </div>
                <div className="rounded-lg bg-muted/30 p-4 text-center">
                  <p className="text-2xl font-bold">{ocrResult.page_count}</p>
                  <p className="text-xs text-muted-foreground">Pages</p>
                </div>
                <div className="rounded-lg bg-muted/30 p-4 text-center">
                  <p className="text-2xl font-bold">
                    {ocrResult.word_count.toLocaleString()}
                  </p>
                  <p className="text-xs text-muted-foreground">Words</p>
                </div>
                <div className="rounded-lg bg-muted/30 p-4 text-center">
                  <p className="text-2xl font-bold">
                    {ocrResult.character_count.toLocaleString()}
                  </p>
                  <p className="text-xs text-muted-foreground">Characters</p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {ocrResult && (
          <div className="mt-6">
            <OcrResultsViewer text={ocrResult.extracted_text} />
          </div>
        )}

        <Card className="mt-6 border-border/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-lg">Metadata Analysis</CardTitle>
            <Badge variant={metadataStatusVariant[metaStatus]}>
              {metadataStatusLabel[metaStatus]}
            </Badge>
          </CardHeader>
          <CardContent className="space-y-6">
            {isMetadataProcessing && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" />
                Extracting metadata…
              </div>
            )}

            {metaStatus === "failed" && metadataStatus?.error_message && (
              <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                {metadataStatus.error_message}
              </p>
            )}

            {metaStatus === "not_extracted" && !isMetadataProcessing && (
              <p className="text-sm text-muted-foreground">
                Metadata has not been extracted yet. Run OCR to extract
                automatically, or use the Extract Metadata button above.
              </p>
            )}

            {metadataResult && (
              <>
                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    General Information
                  </h3>
                  <div className="space-y-2 rounded-lg bg-muted/20 p-4">
                    <MetadataField
                      label="File Type"
                      value={general.file_type ?? document.file_type}
                    />
                    <MetadataField
                      label="File Size"
                      value={
                        general.file_size_human ??
                        formatFileSize(document.file_size)
                      }
                    />
                    <MetadataField
                      label="Created Date"
                      value={general.created_date}
                    />
                    <MetadataField
                      label="Modified Date"
                      value={general.modified_date}
                    />
                  </div>
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    {isPdf ? "PDF Metadata" : "Image Metadata"}
                  </h3>
                  <div className="space-y-2 rounded-lg bg-muted/20 p-4">
                    {isPdf ? (
                      <>
                        <MetadataField label="Author" value={fields.author} />
                        <MetadataField label="Creator" value={fields.creator} />
                        <MetadataField
                          label="Producer"
                          value={fields.producer}
                        />
                        <MetadataField label="Subject" value={fields.subject} />
                        <MetadataField label="Title" value={fields.title} />
                        <MetadataField
                          label="Creation Date"
                          value={fields.creation_date}
                        />
                        <MetadataField
                          label="Modification Date"
                          value={fields.modification_date}
                        />
                        <MetadataField
                          label="Page Count"
                          value={fields.page_count}
                        />
                        <MetadataField
                          label="PDF Version"
                          value={fields.pdf_version}
                        />
                      </>
                    ) : (
                      <>
                        <MetadataField
                          label="Date Taken"
                          value={fields.date_taken}
                        />
                        <MetadataField
                          label="Camera Make"
                          value={fields.camera_make}
                        />
                        <MetadataField
                          label="Camera Model"
                          value={fields.camera_model}
                        />
                        <MetadataField
                          label="Resolution"
                          value={fields.resolution}
                        />
                        <MetadataField
                          label="Software Used"
                          value={fields.software}
                        />
                        <MetadataField label="GPS" value={fields.gps} />
                        <MetadataField label="Format" value={fields.format} />
                        <MetadataField label="Color Mode" value={fields.mode} />
                      </>
                    )}
                  </div>
                </div>

                <MetadataViewer data={metadataResult.metadata_json} />
              </>
            )}
          </CardContent>
        </Card>

        <Card className="mt-6 border-border/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-lg">Forensic Analysis</CardTitle>
            <Badge variant={forensicsStatusVariant[forensicsStatusValue]}>
              {forensicsStatusLabel[forensicsStatusValue]}
            </Badge>
          </CardHeader>
          <CardContent className="space-y-6">
            {isForensicsProcessing && (
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Running forensic analysis…
                </div>
                {forensicsStatus && (
                  <>
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">Progress</span>
                      <span>{forensicsStatus.progress}%</span>
                    </div>
                    <Progress value={forensicsStatus.progress} />
                  </>
                )}
              </div>
            )}

            {forensicsStatusValue === "failed" &&
              forensicsStatus?.error_message && (
                <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                  {forensicsStatus.error_message}
                </p>
              )}

            {forensicsStatusValue === "not_run" && !isForensicsProcessing && (
              <p className="text-sm text-muted-foreground">
                Forensic analysis has not been run. Click &quot;Run Forensic
                Analysis&quot; to generate visual forensic evidence.
              </p>
            )}

            {forensicsResult && (
              <>
                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Scores
                  </h3>
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {formatScore(forensicsResult.ela_score)}
                      </p>
                      <p className="text-xs text-muted-foreground">ELA Score</p>
                    </div>
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {formatScore(forensicsResult.noise_score)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Noise Score
                      </p>
                    </div>
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {formatScore(forensicsResult.compression_score)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Compression Score
                      </p>
                    </div>
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {formatScore(forensicsResult.quality_score)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Quality Score
                      </p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Suspicious Areas
                  </h3>
                  <div className="space-y-2 rounded-lg bg-muted/20 p-4 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">
                        Total Regions
                      </span>
                      <span className="font-medium">
                        {forensicsResult.suspicious_region_count}
                      </span>
                    </div>
                    {forensicsResult.suspicious_regions.length > 0 ? (
                      <div className="mt-3 space-y-2">
                        {forensicsResult.suspicious_regions
                          .slice(0, 10)
                          .map((region, index) => (
                            <div
                              key={`${region.x}-${region.y}-${index}`}
                              className="flex justify-between gap-4 border-t border-border/40 pt-2"
                            >
                              <span className="text-muted-foreground">
                                {region.detection_reason}
                                {region.page_number
                                  ? ` (Page ${region.page_number})`
                                  : ""}
                              </span>
                              <span className="font-mono text-xs">
                                {region.width}×{region.height} @ ({region.x},{" "}
                                {region.y})
                              </span>
                            </div>
                          ))}
                        {forensicsResult.suspicious_regions.length > 10 && (
                          <p className="text-xs text-muted-foreground">
                            +{forensicsResult.suspicious_regions.length - 10}{" "}
                            more regions in forensic summary
                          </p>
                        )}
                      </div>
                    ) : (
                      <p className="text-muted-foreground">
                        No suspicious regions detected.
                      </p>
                    )}
                  </div>
                </div>

                {forensicsResult.ela_image_url && (
                  <ElaPreview
                    imageUrl={forensicsResult.ela_image_url}
                    pageNumber={
                      (forensicsResult.forensic_json.ela_preview_page as
                        | number
                        | undefined) ?? undefined
                    }
                  />
                )}

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Forensic Summary
                  </h3>
                  <MetadataViewer data={forensicsResult.forensic_json} />
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <Card className="mt-6 border-border/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-lg">Anomaly Analysis</CardTitle>
            <div className="flex gap-2">
              <Badge variant={anomalyStatusVariant[anomalyStatusValue]}>
                {anomalyStatusLabel[anomalyStatusValue]}
              </Badge>
              {anomalyResult && (
                <Badge variant={severityVariant[anomalyResult.severity_level]}>
                  {severityLabel[anomalyResult.severity_level]}
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-6">
            {isAnomalyProcessing && (
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Running anomaly analysis…
                </div>
                {anomalyStatus && (
                  <>
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">Progress</span>
                      <span>{anomalyStatus.progress}%</span>
                    </div>
                    <Progress value={anomalyStatus.progress} />
                  </>
                )}
              </div>
            )}

            {anomalyStatusValue === "failed" && anomalyStatus?.error_message && (
              <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                {anomalyStatus.error_message}
              </p>
            )}

            {anomalyStatusValue === "not_run" && !isAnomalyProcessing && (
              <p className="text-sm text-muted-foreground">
                Anomaly analysis has not been run. Complete OCR, metadata, and
                forensics first, then run anomaly detection to identify
                inconsistencies.
              </p>
            )}

            {anomalyResult && (
              <>
                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Overall Summary
                  </h3>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {anomalyResult.anomaly_count}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Anomaly Count
                      </p>
                    </div>
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold capitalize">
                        {anomalyResult.severity_level}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Severity Level
                      </p>
                    </div>
                    <div className="rounded-lg bg-muted/30 p-4 text-center">
                      <p className="text-2xl font-bold">
                        {formatScore(anomalyResult.anomaly_score)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Anomaly Score
                      </p>
                    </div>
                  </div>
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Findings
                  </h3>
                  {anomalyResult.findings.length > 0 ? (
                    <div className="space-y-3">
                      {anomalyResult.findings.map((finding, index) => (
                        <div
                          key={`${finding.anomaly_type}-${index}`}
                          className="rounded-lg border border-border/40 p-4"
                        >
                          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                            <span className="font-medium capitalize">
                              {finding.anomaly_type.replace(/_/g, " ")}
                            </span>
                            <Badge variant={severityVariant[finding.severity]}>
                              {severityLabel[finding.severity]}
                            </Badge>
                          </div>
                          <p className="text-sm text-muted-foreground">
                            {finding.explanation}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <p className="text-sm text-muted-foreground">
                      No anomalies detected.
                    </p>
                  )}
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Raw Analysis
                  </h3>
                  <MetadataViewer data={anomalyResult.anomalies_json} />
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <Card className="mt-6 border-border/50">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-lg">Authenticity Assessment</CardTitle>
            {authenticityResult && (
              <Badge variant={riskVariant[authenticityResult.risk_level]}>
                {authenticityResult.risk_level}
              </Badge>
            )}
          </CardHeader>
          <CardContent className="space-y-6">
            {isAuthenticityProcessing && (
              <div className="space-y-2">
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Calculating authenticity score…
                </div>
                {authenticityStatus && (
                  <>
                    <div className="flex justify-between text-sm">
                      <span className="text-muted-foreground">Progress</span>
                      <span>{authenticityStatus.progress}%</span>
                    </div>
                    <Progress value={authenticityStatus.progress} />
                  </>
                )}
              </div>
            )}

            {authenticityStatusValue === "failed" &&
              authenticityStatus?.error_message && (
                <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                  {authenticityStatus.error_message}
                </p>
              )}

            {authenticityStatusValue === "not_calculated" &&
              !isAuthenticityProcessing && (
                <p className="text-sm text-muted-foreground">
                  Authenticity has not been calculated. Complete all evidence
                  layers first, then calculate authenticity for a transparent
                  assessment.
                </p>
              )}

            {authenticityResult && (
              <>
                <div className="grid gap-6 lg:grid-cols-2">
                  <div className="rounded-xl border border-border/50 bg-muted/20 p-8 text-center">
                    <p className="text-sm font-medium uppercase tracking-wide text-muted-foreground">
                      Final Score
                    </p>
                    <p
                      className={`mt-2 text-5xl font-bold ${scoreTextColor(authenticityResult.final_score)}`}
                    >
                      {Math.round(authenticityResult.final_score)}
                      <span className="text-2xl text-muted-foreground">
                        /100
                      </span>
                    </p>
                  </div>
                  <div className="flex flex-col justify-center rounded-xl border border-primary/20 bg-primary/5 p-6">
                    <p className="text-sm font-medium uppercase tracking-wide text-muted-foreground">
                      Verdict
                    </p>
                    <p className="mt-2 text-2xl font-bold">
                      {authenticityResult.verdict}
                    </p>
                    <Badge
                      className="mt-3 w-fit"
                      variant={riskVariant[authenticityResult.risk_level]}
                    >
                      {authenticityResult.risk_level}
                    </Badge>
                  </div>
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Evidence Breakdown
                  </h3>
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    {[
                      { label: "OCR Score", value: authenticityResult.ocr_score },
                      {
                        label: "Metadata Score",
                        value: authenticityResult.metadata_score,
                      },
                      {
                        label: "Forensic Score",
                        value: authenticityResult.forensic_score,
                      },
                      {
                        label: "Anomaly Score",
                        value: authenticityResult.anomaly_score,
                      },
                    ].map((item) => (
                      <div
                        key={item.label}
                        className="rounded-lg bg-muted/30 p-4 text-center"
                      >
                        <p
                          className={`text-2xl font-bold ${scoreTextColor(item.value)}`}
                        >
                          {Math.round(item.value)}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {item.label}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Key Findings
                  </h3>
                  <ul className="space-y-2 rounded-lg bg-muted/20 p-4 text-sm">
                    {authenticityResult.key_findings.map((finding, i) => (
                      <li key={i} className="flex gap-2">
                        <span className="text-muted-foreground">•</span>
                        <span>{finding}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {authenticityResult.deductions.length > 0 && (
                  <div>
                    <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                      Score Deductions
                    </h3>
                    <div className="space-y-3">
                      {authenticityResult.deductions.map((d, i) => (
                        <div
                          key={i}
                          className="rounded-lg border border-border/40 p-4 text-sm"
                        >
                          <div className="mb-1 flex flex-wrap items-center justify-between gap-2">
                            <span className="font-medium capitalize">
                              {d.evidence_source}
                            </span>
                            <span className="text-destructive">
                              −{d.impact_on_score.toFixed(1)} pts
                            </span>
                          </div>
                          <p className="text-muted-foreground">{d.reason}</p>
                          <Badge
                            variant={
                              severityVariant[
                                d.severity as SeverityLevel
                              ] ?? "secondary"
                            }
                            className="mt-2"
                          >
                            {d.severity}
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div>
                  <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                    Full Assessment Data
                  </h3>
                  <MetadataViewer data={authenticityResult.findings_json} />
                </div>
              </>
            )}
          </CardContent>
        </Card>

        {/* ═══════════════════════════════════════════════════════════
            VERIFICATION REPORT SECTION
        ════════════════════════════════════════════════════════════ */}
        <Card className="mt-6 border-border/50">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <ClipboardList className="h-5 w-5 text-primary" />
              Verification Report
            </CardTitle>
          </CardHeader>
          <CardContent>
            {/* ── Status row ─────────────────────────────────────────── */}
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">Status:</span>
                {!reportStatus || reportStatus.status === "not_generated" ? (
                  <Badge variant="secondary">Not Generated</Badge>
                ) : reportStatus.status === "pending" ||
                  reportStatus.status === "generating" ? (
                  <Badge variant="warning" className="flex items-center gap-1">
                    <Loader2 className="h-3 w-3 animate-spin" />
                    Generating…
                  </Badge>
                ) : reportStatus.status === "completed" ? (
                  <Badge variant="success" className="flex items-center gap-1">
                    <CheckCircle2 className="h-3 w-3" />
                    Completed
                  </Badge>
                ) : (
                  <Badge variant="destructive" className="flex items-center gap-1">
                    <AlertTriangle className="h-3 w-3" />
                    Failed
                  </Badge>
                )}
              </div>

              {/* Generate / Regenerate button */}
              {authenticityStatusValue === "completed" &&
                reportStatus?.status !== "generating" &&
                reportStatus?.status !== "pending" && (
                  <Button
                    variant={
                      reportStatus?.status === "completed"
                        ? "outline"
                        : "default"
                    }
                    onClick={handleGenerateReport}
                    disabled={generatingReport}
                    className="gap-2"
                    id="generate-report-btn"
                  >
                    {generatingReport ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      <ClipboardList className="h-4 w-4" />
                    )}
                    {reportStatus?.status === "completed"
                      ? "Regenerate Report"
                      : "Generate Report"}
                  </Button>
                )}
            </div>

            {/* ── Completed report detail ─────────────────────────────── */}
            {reportResult && reportStatus?.status === "completed" && (
              <div className="space-y-4">
                {/* Metadata row */}
                <div className="grid gap-3 rounded-lg border border-border/40 bg-muted/20 p-4 sm:grid-cols-3">
                  <div>
                    <p className="mb-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Report ID
                    </p>
                    <p className="font-mono text-sm font-medium">
                      {reportResult.report_id}
                    </p>
                  </div>
                  <div>
                    <p className="mb-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Generated
                    </p>
                    <p className="text-sm">
                      {reportResult.completed_at
                        ? new Date(reportResult.completed_at).toLocaleString()
                        : new Date(reportResult.created_at).toLocaleString()}
                    </p>
                  </div>
                  <div>
                    <p className="mb-0.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                      Verdict
                    </p>
                    <p className="text-sm font-medium">
                      {reportResult.report_json?.executive_summary?.verdict ??
                        document?.verdict ??
                        "—"}
                    </p>
                  </div>
                </div>

                {/* Score preview */}
                {reportResult.report_json?.executive_summary?.authenticity_score !=
                  null && (
                  <div className="flex items-center gap-4 rounded-lg border border-border/40 p-4">
                    <div
                      className={`text-4xl font-bold ${
                        (reportResult.report_json.executive_summary
                          .authenticity_score as number) >= 80
                          ? "text-emerald-500"
                          : (reportResult.report_json.executive_summary
                                .authenticity_score as number) >= 50
                            ? "text-amber-500"
                            : "text-destructive"
                      }`}
                    >
                      {Math.round(
                        reportResult.report_json.executive_summary
                          .authenticity_score as number
                      )}
                      <span className="text-xl font-normal text-muted-foreground">
                        /100
                      </span>
                    </div>
                    <div>
                      <p className="text-sm font-semibold">
                        {reportResult.report_json.executive_summary
                          .risk_level as string}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Authenticity Score
                      </p>
                    </div>
                  </div>
                )}

                {/* Download button */}
                {reportResult.pdf_url && (
                  <Button
                    asChild
                    className="w-full gap-2 sm:w-auto"
                    id="download-report-btn"
                  >
                    <a
                      href={reportResult.pdf_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <Download className="h-4 w-4" />
                      Download PDF Report
                    </a>
                  </Button>
                )}
              </div>
            )}

            {/* ── Generating placeholder ──────────────────────────────── */}
            {(reportStatus?.status === "generating" ||
              reportStatus?.status === "pending") && (
              <div className="flex flex-col items-center gap-3 py-8 text-center">
                <Loader2 className="h-10 w-10 animate-spin text-primary" />
                <p className="text-sm font-medium">Building your report…</p>
                <p className="text-xs text-muted-foreground">
                  Collecting evidence, generating PDF — this usually takes 15–30
                  seconds.
                </p>
              </div>
            )}

            {/* ── Empty / pre-generate state ──────────────────────────── */}
            {(!reportStatus || reportStatus.status === "not_generated") &&
              authenticityStatusValue !== "completed" && (
                <p className="text-sm text-muted-foreground">
                  Complete all analyses (OCR → Metadata → Forensics → Anomaly →
                  Authenticity) to unlock report generation.
                </p>
              )}

            {/* ── Failed state ────────────────────────────────────────── */}
            {reportStatus?.status === "failed" && (
              <p className="rounded-lg bg-destructive/10 p-3 text-sm text-destructive">
                {reportStatus.error_message || "Report generation failed. Please try again."}
              </p>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
