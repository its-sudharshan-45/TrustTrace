"use client";

import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  Download,
  Loader2,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { toast } from "sonner";
import {
  analyzeDocument,
  fetchAnalysisStatus,
  fetchVerificationResult,
  type AnalysisStatusResponse,
  type Document,
  type RiskLevel,
  type VerificationResult,
} from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

interface AnalysisPanelProps {
  documentId: string;
  document: Document;
  onComplete?: () => void;
}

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

function scoreColor(score: number | null | undefined): string {
  if (score == null) return "text-muted-foreground";
  if (score >= 80) return "text-emerald-600 dark:text-emerald-400";
  if (score >= 60) return "text-amber-600 dark:text-amber-400";
  return "text-destructive";
}

export function AnalysisPanel({
  documentId,
  document,
  onComplete,
}: AnalysisPanelProps) {
  const [analysisStatus, setAnalysisStatus] =
    useState<AnalysisStatusResponse | null>(null);
  const [verification, setVerification] = useState<VerificationResult | null>(
    null
  );
  const [starting, setStarting] = useState(false);

  const isProcessing =
    analysisStatus?.status === "processing" ||
    analysisStatus?.status === "pending" ||
    document.analysis_status === "processing" ||
    document.analysis_status === "pending";

  const isCompleted =
    analysisStatus?.status === "completed" ||
    document.analysis_status === "completed";

  const isFailed =
    analysisStatus?.status === "failed" || document.analysis_status === "failed";

  const loadStatus = useCallback(async () => {
    try {
      const status = await fetchAnalysisStatus(documentId);
      setAnalysisStatus(status);
      return status;
    } catch {
      return null;
    }
  }, [documentId]);

  const loadVerification = useCallback(async () => {
    try {
      const result = await fetchVerificationResult(documentId);
      setVerification(result);
      return result;
    } catch {
      return null;
    }
  }, [documentId]);

  useEffect(() => {
    void (async () => {
      const status = await loadStatus();
      if (status?.status === "completed") {
        await loadVerification();
      }
    })();
  }, [documentId, loadStatus, loadVerification]);

  useEffect(() => {
    if (!isProcessing) return;

    const interval = setInterval(async () => {
      const status = await loadStatus();
      if (status?.status === "completed") {
        toast.success("Document verification complete!");
        await loadVerification();
        onComplete?.();
      } else if (status?.status === "failed") {
        toast.error(status.error_message || "Analysis failed");
        onComplete?.();
      }
    }, 2500);

    return () => clearInterval(interval);
  }, [isProcessing, loadStatus, loadVerification, onComplete]);

  const handleAnalyze = async (force = false) => {
    setStarting(true);
    try {
      await analyzeDocument(documentId, force);
      toast.success("Analysis started");
      const status = await loadStatus();
      setAnalysisStatus(status);
      onComplete?.();
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to start analysis"
      );
    } finally {
      setStarting(false);
    }
  };

  const progress =
    analysisStatus?.progress_percentage ??
    document.analysis_progress ??
    0;
  const stageLabel =
    analysisStatus?.current_stage_label ??
    document.analysis_stage_label ??
    "Preparing analysis...";

  const showAnalyzeButton =
    !isProcessing &&
    (document.analysis_status === "not_started" ||
      document.analysis_status == null ||
      isFailed ||
      (!isCompleted && !verification));

  const showRetryButton = isFailed && !isProcessing;
  const showReanalyzeButton = isCompleted && !isProcessing && !isFailed;

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="flex items-center gap-2 text-lg">
            <ClipboardList className="h-5 w-5" />
            Document Analysis
          </CardTitle>
          <div className="flex gap-2">
            {showReanalyzeButton && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleAnalyze(true)}
                disabled={starting}
              >
                <RefreshCw className="h-4 w-4" />
                Re-analyze
              </Button>
            )}
            {showRetryButton && (
              <Button
                variant="outline"
                size="sm"
                onClick={() => handleAnalyze(true)}
                disabled={starting}
              >
                <RefreshCw className="h-4 w-4" />
                Retry Analysis
              </Button>
            )}
            {showAnalyzeButton && !showRetryButton && (
              <Button
                size="sm"
                onClick={() => handleAnalyze(false)}
                disabled={starting || isProcessing}
              >
                {starting ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <ShieldCheck className="h-4 w-4" />
                )}
                Analyze Document
              </Button>
            )}
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {isProcessing && (
            <div className="space-y-3">
              <div className="flex items-center justify-between text-sm">
                <span className="flex items-center gap-2 text-muted-foreground">
                  <Loader2 className="h-4 w-4 animate-spin" />
                  {stageLabel}
                </span>
                <span className="font-medium">{progress}%</span>
              </div>
              <Progress value={progress} className="h-2" />
              {analysisStatus?.estimated_completion_seconds != null && (
                <p className="text-xs text-muted-foreground">
                  Estimated time remaining: ~
                  {Math.ceil(analysisStatus.estimated_completion_seconds / 60)}{" "}
                  min
                </p>
              )}
            </div>
          )}

          {isFailed && !isProcessing && (
            <div className="flex items-start gap-3 rounded-lg border border-destructive/30 bg-destructive/5 p-4">
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-destructive" />
              <div>
                <p className="font-medium text-destructive">Analysis failed</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  {analysisStatus?.error_message ||
                    "An error occurred during analysis. Please retry."}
                </p>
              </div>
            </div>
          )}

          {!isProcessing && !isFailed && !isCompleted && !verification && (
            <p className="text-sm text-muted-foreground">
              Run a complete forensic verification pipeline: OCR, metadata
              extraction, visual forensics, anomaly detection, authenticity
              scoring, and professional report generation — all in one click.
            </p>
          )}
        </CardContent>
      </Card>

      {(isCompleted || verification) && verification && (
        <Card className="border-primary/20">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle2 className="h-5 w-5 text-emerald-600" />
              Final Verification Report
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-8">
            <section>
              <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                Authenticity Assessment
              </h3>
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="rounded-lg border p-4">
                  <p className="text-xs text-muted-foreground">Authenticity Score</p>
                  <p
                    className={`mt-1 text-3xl font-bold ${scoreColor(verification.authenticity_score)}`}
                  >
                    {verification.authenticity_score != null
                      ? `${Math.round(verification.authenticity_score)}/100`
                      : "—"}
                  </p>
                </div>
                <div className="rounded-lg border p-4">
                  <p className="text-xs text-muted-foreground">Risk Level</p>
                  <div className="mt-2">
                    {verification.risk_level ? (
                      <Badge variant={riskVariant[verification.risk_level]}>
                        {verification.risk_level}
                      </Badge>
                    ) : (
                      <span className="text-muted-foreground">—</span>
                    )}
                  </div>
                </div>
                <div className="rounded-lg border p-4">
                  <p className="text-xs text-muted-foreground">Verdict</p>
                  <p className="mt-1 font-medium">
                    {verification.verdict ?? "—"}
                  </p>
                </div>
              </div>
            </section>

            <section>
              <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                Evidence Summary
              </h3>
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border p-4">
                  <p className="font-medium">OCR</p>
                  <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                    <li>
                      Confidence:{" "}
                      {verification.ocr.confidence != null
                        ? `${(verification.ocr.confidence * 100).toFixed(1)}%`
                        : "—"}
                    </li>
                    <li>Pages analyzed: {verification.ocr.pages_analyzed}</li>
                  </ul>
                </div>
                <div className="rounded-lg border p-4">
                  <p className="font-medium">Metadata</p>
                  <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                    {verification.metadata.key_findings.length > 0 ? (
                      verification.metadata.key_findings.map((f, i) => (
                        <li key={i}>{f}</li>
                      ))
                    ) : (
                      <li>No key findings</li>
                    )}
                    {verification.metadata.has_suspicious_fields && (
                      <li className="text-amber-600">Suspicious fields detected</li>
                    )}
                  </ul>
                </div>
                <div className="rounded-lg border p-4">
                  <p className="font-medium">Forensics</p>
                  <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                    <li>
                      ELA score:{" "}
                      {verification.forensics.ela_score?.toFixed(2) ?? "—"}
                    </li>
                    <li>
                      Suspicious regions:{" "}
                      {verification.forensics.suspicious_region_count}
                    </li>
                  </ul>
                </div>
                <div className="rounded-lg border p-4">
                  <p className="font-medium">Anomalies</p>
                  <ul className="mt-2 space-y-1 text-sm text-muted-foreground">
                    <li>Count: {verification.anomalies.anomaly_count}</li>
                    <li>
                      Severity: {verification.anomalies.severity_level ?? "—"}
                    </li>
                    {verification.anomalies.top_findings.map((f, i) => (
                      <li key={i}>{f}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </section>

            <section>
              <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-muted-foreground">
                Report
              </h3>
              <div className="flex flex-wrap items-center gap-4 rounded-lg border p-4">
                <div>
                  <p className="text-xs text-muted-foreground">Report ID</p>
                  <p className="font-mono text-sm">
                    {verification.report.report_id ?? "—"}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Generated</p>
                  <p className="text-sm">
                    {verification.report.generated_at
                      ? formatDate(verification.report.generated_at)
                      : verification.analysis_completed_at
                        ? formatDate(verification.analysis_completed_at)
                        : "—"}
                  </p>
                </div>
                {verification.report.pdf_url && (
                  <Button asChild className="ml-auto gap-2">
                    <a
                      href={verification.report.pdf_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <Download className="h-4 w-4" />
                      Download PDF
                    </a>
                  </Button>
                )}
              </div>
            </section>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
