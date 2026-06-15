import Link from "next/link";
import {
  Shield,
  ScanSearch,
  FileCheck,
  Fingerprint,
  ArrowRight,
  Zap,
} from "lucide-react";
import { Navbar } from "@/components/layout/navbar";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

const features = [
  {
    icon: ScanSearch,
    title: "OCR Verification",
    description:
      "Extract and verify text content against document metadata for inconsistencies.",
  },
  {
    icon: Fingerprint,
    title: "Signature Analysis",
    description:
      "Detect forged or tampered signatures using advanced pattern recognition.",
  },
  {
    icon: FileCheck,
    title: "Metadata Forensics",
    description:
      "Analyze document properties, creation dates, and editing history.",
  },
  {
    icon: Shield,
    title: "Tamper Detection",
    description:
      "Identify pixel-level modifications and content alterations in documents.",
  },
];

export default function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />

      <main className="flex-1">
        {/* Hero */}
        <section className="relative overflow-hidden">
          <div className="absolute inset-0 grid-bg opacity-50" />
          <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
          <div className="container relative mx-auto px-4 py-24 md:py-32">
            <div className="mx-auto max-w-3xl text-center">
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-1.5 text-sm text-primary">
                <Zap className="h-3.5 w-3.5" />
                AI-Powered Document Security
              </div>
              <h1 className="mb-6 text-4xl font-bold tracking-tight md:text-6xl">
                Detect Document Forgery{" "}
                <span className="text-primary">Before It&apos;s Too Late</span>
              </h1>
              <p className="mb-8 text-lg text-muted-foreground md:text-xl">
                TrustTrace uses advanced AI to analyze documents for forgery,
                metadata inconsistencies, and tampering. Upload, manage, and
                secure your documents with confidence.
              </p>
              <div className="flex flex-col items-center justify-center gap-4 sm:flex-row">
                <Button size="lg" asChild className="glow-primary">
                  <Link href="/signup">
                    Get Started Free
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button size="lg" variant="outline" asChild>
                  <Link href="/login">Sign In</Link>
                </Button>
              </div>
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="border-t border-border/40 bg-muted/30 py-24">
          <div className="container mx-auto px-4">
            <div className="mb-12 text-center">
              <h2 className="mb-4 text-3xl font-bold tracking-tight">
                Forensic-Grade Analysis
              </h2>
              <p className="mx-auto max-w-2xl text-muted-foreground">
                Phase 1 provides secure document upload and management.
                Future phases will unlock full AI-powered forensic capabilities.
              </p>
            </div>
            <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
              {features.map(({ icon: Icon, title, description }) => (
                <Card
                  key={title}
                  className="border-border/50 bg-card/50 backdrop-blur transition-colors hover:border-primary/30"
                >
                  <CardContent className="pt-6">
                    <div className="mb-4 inline-flex rounded-lg bg-primary/10 p-3">
                      <Icon className="h-5 w-5 text-primary" />
                    </div>
                    <h3 className="mb-2 font-semibold">{title}</h3>
                    <p className="text-sm text-muted-foreground">{description}</p>
                  </CardContent>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="py-24">
          <div className="container mx-auto px-4">
            <div className="mx-auto max-w-2xl rounded-2xl border border-primary/20 bg-primary/5 p-8 text-center md:p-12">
              <Shield className="mx-auto mb-4 h-12 w-12 text-primary" />
              <h2 className="mb-4 text-2xl font-bold md:text-3xl">
                Ready to secure your documents?
              </h2>
              <p className="mb-6 text-muted-foreground">
                Create a free account and start uploading documents for analysis.
              </p>
              <Button size="lg" asChild>
                <Link href="/signup">
                  Create Free Account
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border/40 py-8">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          <p>&copy; {new Date().getFullYear()} TrustTrace. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
