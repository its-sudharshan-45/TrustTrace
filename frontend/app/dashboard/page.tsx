"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Upload, RefreshCw, AlertCircle } from "lucide-react";
import { toast } from "sonner";
import {
  EMPTY_DOCUMENT_LIST,
  fetchDocuments,
  type DocumentListResponse,
} from "@/lib/api";
import { useAuth } from "@/hooks/useAuth";
import { Navbar } from "@/components/layout/navbar";
import { StatsCards } from "@/components/dashboard/stats-cards";
import { DocumentsTable } from "@/components/dashboard/documents-table";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Card, CardContent } from "@/components/ui/card";

export default function DashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const [data, setData] = useState<DocumentListResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!user) return;

    setLoading(true);
    setError(null);

    try {
      const result = await fetchDocuments();
      setData(result);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Failed to load documents";
      setError(message);
      setData(EMPTY_DOCUMENT_LIST);
      toast.error(message);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    if (authLoading || !user) return;

    let cancelled = false;

    void (async () => {
      setLoading(true);
      setError(null);

      try {
        const result = await fetchDocuments();
        if (!cancelled) setData(result);
      } catch (err) {
        if (cancelled) return;
        const message =
          err instanceof Error ? err.message : "Failed to load documents";
        setError(message);
        setData(EMPTY_DOCUMENT_LIST);
        toast.error(message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [authLoading, user]);

  const hasProcessing = data?.documents.some(
    (d) =>
      d.status === "processing" ||
      d.metadata_status === "processing" ||
      d.forensics_status === "processing" ||
      d.anomaly_status === "processing" ||
      d.authenticity_status === "processing" ||
      d.report_status === "generating" ||
      d.report_status === "pending"
  );

  useEffect(() => {
    if (!hasProcessing) return;

    const interval = setInterval(() => {
      loadData();
    }, 4000);

    return () => clearInterval(interval);
  }, [hasProcessing, loadData]);

  const showSkeleton = authLoading || (loading && !data);

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar showNav />

      <main className="container mx-auto flex-1 px-4 py-8">
        <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
            <p className="text-muted-foreground">
              Manage and monitor your uploaded documents
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={loadData}
              disabled={loading || authLoading || !user}
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
            <Button size="sm" asChild>
              <Link href="/upload">
                <Upload className="h-4 w-4" />
                Upload Document
              </Link>
            </Button>
          </div>
        </div>

        {showSkeleton ? (
          <div className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <Skeleton key={i} className="h-28 rounded-xl" />
              ))}
            </div>
            <Skeleton className="h-64 rounded-xl" />
          </div>
        ) : (
          <div className="space-y-8">
            {error && (
              <Card className="border-destructive/30 bg-destructive/5">
                <CardContent className="flex items-center gap-3 py-4">
                  <AlertCircle className="h-5 w-5 shrink-0 text-destructive" />
                  <div className="flex-1">
                    <p className="text-sm font-medium">Could not load documents</p>
                    <p className="text-sm text-muted-foreground">{error}</p>
                  </div>
                  <Button variant="outline" size="sm" onClick={loadData}>
                    Retry
                  </Button>
                </CardContent>
              </Card>
            )}
            {data && <StatsCards stats={data.stats} />}
            {data && (
              <DocumentsTable documents={data.documents} onRefresh={loadData} />
            )}
          </div>
        )}
      </main>
    </div>
  );
}
