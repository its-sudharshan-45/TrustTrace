"use client";

import { motion } from "framer-motion";
import { CheckCircle2, ShieldAlert, FileText, Check, Layout, Search, Settings, ShieldCheck, Database, Eye } from "lucide-react";

export function DashboardPreview() {
  const checkList = [
    { label: "OCR Verified", detail: "Text content aligns perfectly" },
    { label: "Metadata Checked", detail: "Original timestamps valid" },
    { label: "Forensics Completed", detail: "No visual manipulation detected" },
    { label: "No Critical Anomalies", detail: "High integrity scan profile" },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 30 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.8, ease: "easeOut" }}
      className="relative w-full overflow-hidden rounded-2xl border border-border/50 bg-card text-card-foreground shadow-2xl"
    >
      {/* SaaS App Header / Windows Titlebar Bar */}
      <div className="flex h-12 items-center justify-between border-b border-border/40 bg-muted/20 px-4">
        <div className="flex items-center gap-2">
          <div className="flex gap-1.5">
            <span className="h-3 w-3 rounded-full bg-red-400/80" />
            <span className="h-3 w-3 rounded-full bg-yellow-400/80" />
            <span className="h-3 w-3 rounded-full bg-green-400/80" />
          </div>
          <span className="ml-3 text-xs font-medium text-muted-foreground tracking-wide select-none">
            trusttrace.app/scan/INV-9283
          </span>
        </div>
        <div className="flex items-center gap-1.5 rounded-md bg-background px-2.5 py-1 text-xs text-muted-foreground border border-border/40">
          <ShieldCheck className="h-3.5 w-3.5 text-primary" />
          <span>Secured by TrustTrace AI</span>
        </div>
      </div>

      {/* Main SaaS Interface Layout */}
      <div className="flex min-h-[400px] flex-col lg:flex-row">
        {/* Mock Sidebar (Desktop Only) */}
        <div className="hidden lg:flex w-52 flex-col border-r border-border/40 bg-muted/10 p-4 gap-6 select-none">
          <div className="flex items-center gap-2 text-primary font-semibold text-xs tracking-wider uppercase">
            <Layout className="h-4 w-4" />
            <span>Workspace</span>
          </div>
          <nav className="flex flex-col gap-1">
            <div className="flex items-center gap-2.5 rounded-lg bg-primary/10 px-3 py-2 text-xs font-semibold text-primary">
              <ShieldCheck className="h-4 w-4" />
              <span>Verify Scan</span>
            </div>
            <div className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs text-muted-foreground hover:bg-muted/30">
              <Database className="h-4 w-4" />
              <span>Document Logs</span>
            </div>
            <div className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs text-muted-foreground hover:bg-muted/30">
              <Search className="h-4 w-4" />
              <span>History</span>
            </div>
            <div className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs text-muted-foreground hover:bg-muted/30">
              <Settings className="h-4 w-4" />
              <span>Settings</span>
            </div>
          </nav>
          <div className="mt-auto rounded-xl bg-gradient-to-br from-primary/5 to-transparent p-3.5 border border-primary/10">
            <p className="text-[11px] font-semibold text-foreground mb-1">API Integrations</p>
            <p className="text-[10px] text-muted-foreground leading-relaxed">
              Connect TrustTrace directly to your HRMS or ERP system.
            </p>
          </div>
        </div>

        {/* Dashboard Main Content Area */}
        <div className="flex-1 p-6 sm:p-8 flex flex-col gap-6">
          {/* File Identification Block */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border/30 pb-5">
            <div className="flex items-start gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-primary/10 border border-primary/20 mt-0.5">
                <FileText className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h4 className="font-semibold text-base">Degree_Certificate.pdf</h4>
                <div className="flex items-center gap-2 mt-1">
                  <span className="text-xs text-muted-foreground">PDF Document • 1.2 MB</span>
                  <span className="h-1 w-1 rounded-full bg-muted-foreground/30" />
                  <span className="text-xs text-muted-foreground">Uploaded just now</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <span className="rounded-full bg-emerald-500/10 border border-emerald-500/20 px-3 py-1 text-xs font-semibold text-emerald-500 flex items-center gap-1.5">
                <Check className="h-3.5 w-3.5" />
                Likely Authentic
              </span>
            </div>
          </div>

          {/* Verification Indicators (Score & Checklist Grid) */}
          <div className="grid gap-6 md:grid-cols-12 items-center">
            {/* Score Ring Gauge */}
            <div className="md:col-span-5 flex flex-col items-center justify-center border-b md:border-b-0 md:border-r border-border/30 pb-6 md:pb-0 md:pr-6">
              <div className="relative flex h-36 w-36 items-center justify-center">
                {/* SVG Circle Track and Score Ring */}
                <svg className="absolute inset-0 h-full w-full -rotate-90" viewBox="0 0 100 100">
                  {/* Outer track */}
                  <circle
                    cx="50"
                    cy="50"
                    r="40"
                    className="stroke-muted/30"
                    strokeWidth="8"
                    fill="transparent"
                  />
                  {/* Colored progress bar */}
                  <motion.circle
                    cx="50"
                    cy="50"
                    r="40"
                    className="stroke-primary"
                    strokeWidth="8"
                    fill="transparent"
                    strokeDasharray="251.2"
                    initial={{ strokeDashoffset: 251.2 }}
                    animate={{ strokeDashoffset: 251.2 * (1 - 92 / 100) }}
                    transition={{ duration: 1.2, ease: "easeOut", delay: 0.3 }}
                    strokeLinecap="round"
                  />
                </svg>
                {/* Text inside Ring */}
                <div className="text-center z-10">
                  <span className="text-4xl font-extrabold tracking-tight">92</span>
                  <span className="text-sm text-muted-foreground"> / 100</span>
                  <p className="text-[10px] font-semibold tracking-wider text-muted-foreground uppercase mt-1">
                    Security Score
                  </p>
                </div>
              </div>

              <div className="mt-4 text-center">
                <span className="text-xs text-muted-foreground block mb-0.5">Risk Level Assessment</span>
                <span className="text-xs font-bold text-emerald-500">Low Risk • 8% Tamper Probability</span>
              </div>
            </div>

            {/* Verification Checklist */}
            <div className="md:col-span-7 flex flex-col gap-3">
              <h5 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                Authenticity Checks
              </h5>
              <div className="flex flex-col gap-2.5">
                {checkList.map((item, index) => (
                  <motion.div
                    key={item.label}
                    initial={{ opacity: 0, x: 20 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.4, delay: 0.5 + index * 0.1 }}
                    className="flex items-center justify-between rounded-lg border border-border/40 bg-muted/5 p-3 hover:bg-muted/10 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/10 text-emerald-500">
                        <Check className="h-3 w-3 stroke-[3]" />
                      </div>
                      <div className="flex flex-col">
                        <span className="text-xs font-semibold text-foreground">{item.label}</span>
                        <span className="text-[10px] text-muted-foreground">{item.detail}</span>
                      </div>
                    </div>
                    <span className="text-[10px] font-bold text-emerald-500 uppercase tracking-wide">
                      Pass
                    </span>
                  </motion.div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </motion.div>
  );
}
