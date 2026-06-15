-- TrustTrace Phase 3A: Visual Document Forensics

CREATE TABLE IF NOT EXISTS public.forensic_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    progress INT NOT NULL DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.forensic_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    job_id UUID NOT NULL UNIQUE REFERENCES public.forensic_jobs(id) ON DELETE CASCADE,
    ela_score NUMERIC(8, 6),
    noise_score NUMERIC(8, 6),
    compression_score NUMERIC(8, 6),
    quality_score NUMERIC(8, 6),
    suspicious_region_count INT NOT NULL DEFAULT 0,
    forensic_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_forensic_jobs_document_id
    ON public.forensic_jobs(document_id);
CREATE INDEX IF NOT EXISTS idx_forensic_jobs_user_id
    ON public.forensic_jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_forensic_jobs_status
    ON public.forensic_jobs(status);
CREATE INDEX IF NOT EXISTS idx_forensic_results_document_id
    ON public.forensic_results(document_id);
CREATE INDEX IF NOT EXISTS idx_forensic_results_job_id
    ON public.forensic_results(job_id);

CREATE OR REPLACE FUNCTION public.set_forensic_jobs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS forensic_jobs_updated_at ON public.forensic_jobs;
CREATE TRIGGER forensic_jobs_updated_at
    BEFORE UPDATE ON public.forensic_jobs
    FOR EACH ROW EXECUTE FUNCTION public.set_forensic_jobs_updated_at();

ALTER TABLE public.forensic_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.forensic_results ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own forensic jobs"
    ON public.forensic_jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own forensic jobs"
    ON public.forensic_jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own forensic jobs"
    ON public.forensic_jobs FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own forensic jobs"
    ON public.forensic_jobs FOR DELETE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view own forensic results"
    ON public.forensic_results FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = forensic_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own forensic results"
    ON public.forensic_results FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = forensic_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can update own forensic results"
    ON public.forensic_results FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = forensic_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can delete own forensic results"
    ON public.forensic_results FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = forensic_results.document_id
            AND d.user_id = auth.uid()
        )
    );
