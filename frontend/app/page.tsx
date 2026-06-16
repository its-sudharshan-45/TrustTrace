"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ScanSearch,
  Fingerprint,
  Database,
  AlertTriangle,
  Gauge,
  FileText,
  UploadCloud,
  Briefcase,
  GraduationCap,
  Building2,
  Scale,
  ArrowRight,
  ShieldAlert,
} from "lucide-react";
import { useAuth } from "@/hooks/useAuth";
import { LandingNavbar } from "@/components/layout/landing-navbar";
import { DashboardPreview } from "@/components/landing/dashboard-preview";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function LandingPage() {
  const { profile } = useAuth();

  const handleLearnMoreClick = (e: React.MouseEvent<HTMLAnchorElement | HTMLButtonElement>) => {
    e.preventDefault();
    const target = document.getElementById("features");
    if (target) {
      const yOffset = -64;
      const y = target.getBoundingClientRect().top + window.pageYOffset + yOffset;
      window.scrollTo({ top: y, behavior: "smooth" });
    }
  };

  const fadeInUp = {
    hidden: { opacity: 0, y: 20 },
    visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
  };

  const staggerContainer = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.1,
      },
    },
  };

  const features = [
    {
      icon: ScanSearch,
      title: "OCR Extraction",
      description: "Extract and analyze text from PDF and image documents with precision.",
    },
    {
      icon: Database,
      title: "Metadata Intelligence",
      description: "Inspect document history, properties, and hidden creator/editor information.",
    },
    {
      icon: Fingerprint,
      title: "Digital Forensics",
      description: "Detect visual manipulation, cloning, and anomalies using forensic analysis.",
    },
    {
      icon: AlertTriangle,
      title: "Anomaly Detection",
      description: "Identify suspicious patterns, layout inconsistencies, and spacing irregularities.",
    },
    {
      icon: Gauge,
      title: "Authenticity Scoring",
      description: "Provide explainable trust scores and comprehensive document risk assessments.",
    },
    {
      icon: FileText,
      title: "Verification Reports",
      description: "Generate professional forensic-grade reports containing complete analysis findings.",
    },
  ];

  const steps = [
    { icon: UploadCloud, title: "Upload Document" },
    { icon: ScanSearch, title: "OCR Analysis" },
    { icon: Database, title: "Metadata Analysis" },
    { icon: Fingerprint, title: "Digital Forensics" },
    { icon: AlertTriangle, title: "Anomaly Detection" },
    { icon: Gauge, title: "Authenticity Assessment" },
    { icon: FileText, title: "Verification Report" },
  ];

  const useCases = [
    {
      icon: Briefcase,
      title: "Recruiters",
      description: "Verify candidate resumes, professional certificates, and identity documents.",
    },
    {
      icon: GraduationCap,
      title: "Educational Institutions",
      description: "Validate academic transcripts, degrees, and student records.",
    },
    {
      icon: Building2,
      title: "Businesses",
      description: "Verify vendor invoices, legal contracts, purchase orders, and official slips.",
    },
    {
      icon: Scale,
      title: "Legal & Government Organizations",
      description: "Support evidence-based document verification and forensic legal analysis.",
    },
  ];

  return (
    <div className="flex min-h-screen flex-col overflow-x-hidden">
      <LandingNavbar />

      <main className="flex-1">
        {/* 1. HERO SECTION */}
        <section className="relative flex flex-col items-center justify-center pt-20 pb-24 lg:pt-32 lg:pb-36 px-4">
          {/* Subtle grid background */}
          <div className="absolute inset-0 grid-bg opacity-[0.15] dark:opacity-[0.07] pointer-events-none" />
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent pointer-events-none" />

          <div className="container mx-auto max-w-6xl relative z-10 flex flex-col items-center text-center gap-16">
            <motion.div
              initial="hidden"
              animate="visible"
              variants={staggerContainer}
              className="max-w-4xl flex flex-col items-center text-center"
            >
              {/* Product Badge */}
              <motion.div
                variants={fadeInUp}
                className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-1.5 text-xs font-semibold text-primary uppercase tracking-wider"
              >
                <span className="flex h-2 w-2 rounded-full bg-primary animate-pulse" />
                Enterprise Document Security
              </motion.div>

              {/* Main Headline */}
              <motion.h1
                variants={fadeInUp}
                className="mb-6 text-3xl font-extrabold tracking-tight md:text-5xl lg:text-6xl leading-tight"
              >
                AI-Powered Document Verification & Forgery Detection
              </motion.h1>

              {/* Description */}
              <motion.p
                variants={fadeInUp}
                className="mb-10 text-base sm:text-lg lg:text-xl text-muted-foreground max-w-2xl leading-relaxed"
              >
                TrustTrace verifies document authenticity using OCR, metadata intelligence, digital forensics, anomaly detection, explainable authenticity scoring, and professional verification reports.
              </motion.p>

              {/* Action Buttons */}
              <motion.div
                variants={fadeInUp}
                className="flex flex-col items-center justify-center gap-4 sm:flex-row w-full sm:w-auto"
              >
                <Button size="lg" asChild className="rounded-xl px-8 shadow-md hover:shadow-lg transition-all w-full sm:w-auto font-medium">
                  <Link href={profile ? "/dashboard" : "/signup"}>
                    Start Verification
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" onClick={handleLearnMoreClick} className="rounded-xl px-8 w-full sm:w-auto font-medium">
                  Learn More
                </Button>
              </motion.div>
            </motion.div>

            {/* Dashboard Visual Mockup */}
            <div className="w-full max-w-4xl">
              <DashboardPreview />
            </div>
          </div>
        </section>

        {/* 2. FEATURES SECTION */}
        <section id="features" className="scroll-mt-20 py-24 border-t border-border/40 bg-muted/10">
          <div className="container mx-auto max-w-6xl px-4">
            <div className="mb-16 text-center">
              <h2 className="mb-4 text-3xl font-bold tracking-tight sm:text-4xl">
                Advanced Analytical Capabilities
              </h2>
              <p className="mx-auto max-w-2xl text-muted-foreground text-sm sm:text-base">
                TrustTrace runs multi-layered verification algorithms across different dimensions of a document to reveal inconsistencies.
              </p>
            </div>

            <motion.div
              initial="hidden"
              whileInView="visible"
              viewport={{ once: true, margin: "-100px" }}
              variants={staggerContainer}
              className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3"
            >
              {features.map(({ icon: Icon, title, description }) => (
                <motion.div key={title} variants={fadeInUp} className="group">
                  <Card className="h-full border-border/50 bg-card/60 transition-all duration-300 hover:border-primary/40 hover:shadow-md rounded-xl">
                    <CardHeader className="pt-6 px-6 pb-3">
                      <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
                        <Icon className="h-5 w-5" />
                      </div>
                      <CardTitle className="text-lg font-bold group-hover:text-primary transition-colors">
                        {title}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="px-6 pb-6 pt-0">
                      <p className="text-sm text-muted-foreground leading-relaxed">
                        {description}
                      </p>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </motion.div>
          </div>
        </section>

        {/* 3. HOW IT WORKS SECTION */}
        <section id="how-it-works" className="scroll-mt-20 py-24 border-t border-border/40">
          <div className="container mx-auto max-w-6xl px-4">
            <div className="mb-16 text-center">
              <h2 className="mb-4 text-3xl font-bold tracking-tight sm:text-4xl">
                How TrustTrace Works
              </h2>
              <p className="mx-auto max-w-2xl text-muted-foreground text-sm sm:text-base">
                Our verification pipeline runs automatically, generating a comprehensive forensic report.
              </p>
            </div>

            {/* Desktop Timeline */}
            <div className="hidden lg:block relative py-8">
              {/* Connecting line */}
              <div className="absolute top-1/2 left-4 right-4 h-0.5 -translate-y-1/2 bg-border pointer-events-none" />

              <div className="grid grid-cols-7 gap-4 relative z-10">
                {steps.map(({ icon: Icon, title }, idx) => (
                  <div key={title} className="flex flex-col items-center text-center px-2">
                    <div className="relative flex h-14 w-14 items-center justify-center rounded-full border border-border bg-card shadow-sm text-primary transition-transform hover:scale-110">
                      <Icon className="h-6 w-6" />
                      <div className="absolute -bottom-1.5 -right-1.5 flex h-5 w-5 items-center justify-center rounded-full bg-primary text-[10px] font-bold text-primary-foreground border border-background">
                        {idx + 1}
                      </div>
                    </div>
                    <span className="mt-5 text-xs font-semibold text-foreground max-w-[120px] leading-tight">
                      {title}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Mobile Vertical Timeline */}
            <div className="lg:hidden flex flex-col gap-6 max-w-md mx-auto">
              {steps.map(({ icon: Icon, title }, idx) => (
                <div key={title} className="flex items-center gap-4">
                  <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-border bg-card shadow-sm text-primary relative">
                    <Icon className="h-5 w-5" />
                    <div className="absolute -bottom-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-primary text-[9px] font-bold text-primary-foreground border border-background">
                      {idx + 1}
                    </div>
                  </div>
                  <div className="flex-1 border-b border-border/30 pb-3">
                    <span className="text-sm font-semibold text-foreground">
                      {title}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 4. USE CASES SECTION */}
        <section id="use-cases" className="scroll-mt-20 py-24 border-t border-border/40 bg-muted/10">
          <div className="container mx-auto max-w-6xl px-4">
            <div className="mb-16 text-center">
              <h2 className="mb-4 text-3xl font-bold tracking-tight sm:text-4xl">
                Industry Applications
              </h2>
              <p className="mx-auto max-w-2xl text-muted-foreground text-sm sm:text-base">
                Flexible document security custom-tailored to protect accuracy and trust across industries.
              </p>
            </div>

            <motion.div
              initial="hidden"
              whileInView="visible"
              viewport={{ once: true, margin: "-100px" }}
              variants={staggerContainer}
              className="grid gap-6 sm:grid-cols-2"
            >
              {useCases.map(({ icon: Icon, title, description }) => (
                <motion.div key={title} variants={fadeInUp}>
                  <Card className="h-full border-border/50 bg-card/60 transition-all hover:shadow-sm rounded-xl">
                    <CardHeader className="flex flex-row items-center gap-4 space-y-0 pt-6 px-6 pb-4">
                      <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary shrink-0">
                        <Icon className="h-5 w-5" />
                      </div>
                      <CardTitle className="text-lg font-bold">
                        {title}
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="px-6 pb-6">
                      <p className="text-sm text-muted-foreground leading-relaxed">
                        {description}
                      </p>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </motion.div>
          </div>
        </section>

        {/* 5. FINAL CALL TO ACTION */}
        <section className="py-24 border-t border-border/40 relative">
          <div className="absolute inset-0 bg-gradient-to-t from-primary/5 via-transparent to-transparent pointer-events-none" />

          <div className="container mx-auto max-w-4xl px-4 relative z-10 text-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 0.6 }}
              className="flex flex-col items-center"
            >
              <h2 className="mb-4 text-3xl font-extrabold tracking-tight sm:text-4xl lg:text-5xl max-w-2xl">
                Verify Documents With Confidence
              </h2>
              <p className="mb-10 text-base sm:text-lg text-muted-foreground max-w-2xl leading-relaxed">
                Experience AI-assisted document verification with transparent evidence, risk analysis, and professional forensic reports.
              </p>

              <div className="flex flex-col items-center justify-center gap-4 sm:flex-row w-full sm:w-auto">
                <Button size="lg" asChild className="rounded-xl px-8 shadow-sm hover:shadow-md w-full sm:w-auto font-medium">
                  <Link href={profile ? "/dashboard" : "/signup"}>
                    Start Verification
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" onClick={handleLearnMoreClick} className="rounded-xl px-8 w-full sm:w-auto font-medium">
                  Learn More
                </Button>
              </div>
            </motion.div>
          </div>
        </section>
      </main>

      {/* Spacing instead of footer */}
      <div className="h-16 w-full" />
    </div>
  );
}
