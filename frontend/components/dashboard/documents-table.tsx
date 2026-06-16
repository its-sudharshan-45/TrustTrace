"use client";

import { useState } from "react";
import Link from "next/link";
import { Download, ExternalLink, Eye, Loader2, ShieldCheck, Trash2 } from "lucide-react";
import { toast } from "sonner";
import {
  analyzeDocument,
  deleteDocument,
  type Document,
  type AnomalyStatus,
  type ForensicsStatus,
  type MetadataStatus,
  type ReportStatus,
  type RiskLevel,
  type SeverityLevel,
} from "@/lib/api";
import { formatDate, formatFileSize } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

interface DocumentsTableProps {
  documents: Document[];
  onRefresh: () => void;
}

const statusVariant: Record<
  Document["status"],
  "info" | "warning" | "success" | "destructive"
> = {
  uploaded: "info",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const statusLabel: Record<Document["status"], string> = {
  uploaded: "Uploaded",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const metadataStatusVariant: Record<
  MetadataStatus,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_extracted: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const metadataStatusLabel: Record<MetadataStatus, string> = {
  not_extracted: "Not Extracted",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const forensicsStatusVariant: Record<
  ForensicsStatus,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_run: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const forensicsStatusLabel: Record<ForensicsStatus, string> = {
  not_run: "Not Run",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

const anomalyStatusVariant: Record<
  AnomalyStatus,
  "secondary" | "warning" | "success" | "destructive"
> = {
  not_run: "secondary",
  processing: "warning",
  completed: "success",
  failed: "destructive",
};

const anomalyStatusLabel: Record<AnomalyStatus, string> = {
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

const reportStatusVariant: Record<
  ReportStatus,
  "secondary" | "warning" | "success" | "destructive" | "info"
> = {
  not_generated: "secondary",
  pending: "warning",
  generating: "warning",
  completed: "success",
  failed: "destructive",
};

function scoreColor(score: number | null | undefined): string {
  if (score == null) return "text-muted-foreground";
  if (score >= 80) return "text-emerald-600 dark:text-emerald-400";
  if (score >= 60) return "text-amber-600 dark:text-amber-400";
  return "text-destructive";
}

export function DocumentsTable({ documents, onRefresh }: DocumentsTableProps) {
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [analyzingId, setAnalyzingId] = useState<string | null>(null);

  const handleDelete = async () => {
    if (!deleteId) return;
    setDeleting(true);
    try {
      await deleteDocument(deleteId);
      toast.success("Document deleted successfully");
      setDeleteId(null);
      onRefresh();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Delete failed");
    } finally {
      setDeleting(false);
    }
  };

  const handleAnalyze = async (docId: string, force = false) => {
    setAnalyzingId(docId);
    try {
      await analyzeDocument(docId, force);
      toast.success("Analysis started");
      onRefresh();
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : "Failed to start analysis"
      );
    } finally {
      setAnalyzingId(null);
    }
  };

  if (documents.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-border/50 py-16 text-center">
        <p className="text-lg font-medium text-muted-foreground">No documents yet</p>
        <p className="mt-1 text-sm text-muted-foreground">
          Upload your first document to get started
        </p>
      </div>
    );
  }

  return (
    <>
      <div className="overflow-x-auto rounded-xl border border-border/50">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Document Name</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Upload Date</TableHead>
              <TableHead>File Size</TableHead>
              <TableHead>OCR Status</TableHead>
              <TableHead>Metadata Status</TableHead>
              <TableHead>Forensics Status</TableHead>
              <TableHead>Suspicious Regions</TableHead>
              <TableHead>Anomaly Status</TableHead>
              <TableHead>Anomaly Count</TableHead>
              <TableHead>Severity</TableHead>
              <TableHead>Auth Score</TableHead>
              <TableHead>Risk Level</TableHead>
              <TableHead>Verdict</TableHead>
              <TableHead>Pages</TableHead>
              <TableHead>OCR Confidence</TableHead>
              <TableHead>Report</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {documents.map((doc) => (
              <TableRow key={doc.id}>
                <TableCell className="font-medium">
                  <Link
                    href={`/documents/${doc.id}`}
                    className="hover:text-primary hover:underline"
                  >
                    {doc.file_name}
                  </Link>
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {doc.file_type.split("/").pop()?.toUpperCase()}
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {formatDate(doc.upload_date)}
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {formatFileSize(doc.file_size)}
                </TableCell>
                <TableCell>
                  <Badge variant={statusVariant[doc.status]}>
                    {statusLabel[doc.status]}
                  </Badge>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={
                      metadataStatusVariant[
                      doc.metadata_status ?? "not_extracted"
                      ]
                    }
                  >
                    {
                      metadataStatusLabel[
                      doc.metadata_status ?? "not_extracted"
                      ]
                    }
                  </Badge>
                </TableCell>
                <TableCell>
                  <Badge
                    variant={
                      forensicsStatusVariant[
                      doc.forensics_status ?? "not_run"
                      ]
                    }
                  >
                    {
                      forensicsStatusLabel[
                      doc.forensics_status ?? "not_run"
                      ]
                    }
                  </Badge>
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {doc.suspicious_region_count ?? "—"}
                </TableCell>
                <TableCell>
                  <Badge
                    variant={
                      anomalyStatusVariant[doc.anomaly_status ?? "not_run"]
                    }
                  >
                    {anomalyStatusLabel[doc.anomaly_status ?? "not_run"]}
                  </Badge>
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {doc.anomaly_count ?? "—"}
                </TableCell>
                <TableCell>
                  {doc.severity_level ? (
                    <Badge variant={severityVariant[doc.severity_level]}>
                      {severityLabel[doc.severity_level]}
                    </Badge>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </TableCell>
                <TableCell>
                  <span className={`font-semibold ${scoreColor(doc.final_score)}`}>
                    {doc.final_score != null
                      ? `${Math.round(doc.final_score)}/100`
                      : "—"}
                  </span>
                </TableCell>
                <TableCell>
                  {doc.risk_level && doc.risk_level in riskVariant ? (
                    <Badge variant={riskVariant[doc.risk_level as RiskLevel]}>
                      {doc.risk_level}
                    </Badge>
                  ) : (
                    <span className="text-muted-foreground">—</span>
                  )}
                </TableCell>
                <TableCell className="max-w-[140px] truncate text-sm">
                  {doc.verdict ?? "—"}
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {doc.ocr_page_count ?? "—"}
                </TableCell>
                <TableCell className="text-muted-foreground">
                  {doc.ocr_confidence != null
                    ? `${(doc.ocr_confidence * 100).toFixed(1)}%`
                    : "—"}
                </TableCell>
                {/* ── Report column ─────────────────────────────── */}
                <TableCell>
                  {doc.report_status === "completed" && doc.pdf_url ? (
                    <Button
                      variant="outline"
                      size="sm"
                      asChild
                      className="gap-1.5 text-xs"
                    >
                      <a
                        href={doc.pdf_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        title={`Download report ${doc.report_id ?? ""}`}
                      >
                        <Download className="h-3.5 w-3.5" />
                        PDF
                      </a>
                    </Button>
                  ) : doc.report_status === "generating" ||
                    doc.report_status === "pending" ? (
                    <Badge variant={reportStatusVariant["generating"]}>
                      <Loader2 className="mr-1 h-3 w-3 animate-spin" />
                      Generating
                    </Badge>
                  ) : doc.report_status === "failed" ? (
                    <Badge variant="destructive">Failed</Badge>
                  ) : (
                    <span className="text-muted-foreground text-xs">—</span>
                  )}
                </TableCell>
                <TableCell className="text-right">
                  <div className="flex justify-end gap-1">
                    {(() => {
                      const analysisStatus = doc.analysis_status ?? "not_started";
                      const isAnalyzing =
                        analysisStatus === "processing" ||
                        analysisStatus === "pending" ||
                        analyzingId === doc.id;

                      if (isAnalyzing) {
                        return (
                          <Button
                            variant="outline"
                            size="sm"
                            disabled
                            className="gap-1.5 text-xs"
                          >
                            <Loader2 className="h-3.5 w-3.5 animate-spin" />
                            {doc.analysis_stage_label ?? "Analyzing..."}
                          </Button>
                        );
                      }

                      return (
                        <Button
                          variant="default"
                          size="sm"
                          className="gap-1.5 text-xs"
                          disabled={analyzingId === doc.id}
                          onClick={() =>
                            handleAnalyze(
                              doc.id,
                              analysisStatus === "completed"
                            )
                          }
                        >
                          <ShieldCheck className="h-3.5 w-3.5" />
                          {analysisStatus === "failed"
                            ? "Retry"
                            : analysisStatus === "completed"
                              ? "Re-analyze"
                              : "Analyze"}
                        </Button>
                      );
                    })()}
                    <Button variant="ghost" size="icon" asChild title="Details">
                      <Link href={`/documents/${doc.id}`}>
                        <Eye className="h-4 w-4" />
                      </Link>
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      asChild
                      disabled={!doc.storage_url}
                    >
                      <a
                        href={doc.storage_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        title="View document"
                      >
                        <ExternalLink className="h-4 w-4" />
                      </a>
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => setDeleteId(doc.id)}
                      title="Delete document"
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <Dialog open={!!deleteId} onOpenChange={() => setDeleteId(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete document</DialogTitle>
            <DialogDescription>
              This action cannot be undone. The document will be permanently
              removed from storage.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteId(null)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDelete}
              disabled={deleting}
            >
              {deleting ? "Deleting..." : "Delete"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
