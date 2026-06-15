-- TrustTrace Phase 5: Professional Forensic Report Generator

CREATE TABLE IF NOT EXISTS public.verification_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    report_id TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'generating', 'completed', 'failed')),
    report_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    pdf_storage_path TEXT,
    pdf_url TEXT,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_verification_reports_document_id
    ON public.verification_reports(document_id);
CREATE INDEX IF NOT EXISTS idx_verification_reports_user_id
    ON public.verification_reports(user_id);
CREATE INDEX IF NOT EXISTS idx_verification_reports_report_id
    ON public.verification_reports(report_id);
CREATE INDEX IF NOT EXISTS idx_verification_reports_status
    ON public.verification_reports(status);
CREATE INDEX IF NOT EXISTS idx_verification_reports_created_at
    ON public.verification_reports(created_at DESC);

ALTER TABLE public.verification_reports ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own verification reports"
    ON public.verification_reports FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own verification reports"
    ON public.verification_reports FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own verification reports"
    ON public.verification_reports FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own verification reports"
    ON public.verification_reports FOR DELETE
    USING (auth.uid() = user_id);
