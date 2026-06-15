-- TrustTrace Phase 4: Authenticity Scoring Engine

CREATE TABLE IF NOT EXISTS public.authenticity_jobs (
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

CREATE TABLE IF NOT EXISTS public.authenticity_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    job_id UUID NOT NULL UNIQUE REFERENCES public.authenticity_jobs(id) ON DELETE CASCADE,
    final_score NUMERIC(6, 2) NOT NULL DEFAULT 0,
    risk_level TEXT NOT NULL DEFAULT 'Medium Risk'
        CHECK (risk_level IN (
            'Very Low Risk', 'Low Risk', 'Medium Risk', 'High Risk', 'Critical Risk'
        )),
    verdict TEXT NOT NULL DEFAULT 'Requires Manual Review',
    ocr_score NUMERIC(6, 2) NOT NULL DEFAULT 0,
    metadata_score NUMERIC(6, 2) NOT NULL DEFAULT 0,
    forensic_score NUMERIC(6, 2) NOT NULL DEFAULT 0,
    anomaly_score NUMERIC(6, 2) NOT NULL DEFAULT 0,
    findings_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_authenticity_jobs_document_id
    ON public.authenticity_jobs(document_id);
CREATE INDEX IF NOT EXISTS idx_authenticity_jobs_user_id
    ON public.authenticity_jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_authenticity_jobs_status
    ON public.authenticity_jobs(status);
CREATE INDEX IF NOT EXISTS idx_authenticity_results_document_id
    ON public.authenticity_results(document_id);

CREATE OR REPLACE FUNCTION public.set_authenticity_jobs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS authenticity_jobs_updated_at ON public.authenticity_jobs;
CREATE TRIGGER authenticity_jobs_updated_at
    BEFORE UPDATE ON public.authenticity_jobs
    FOR EACH ROW EXECUTE FUNCTION public.set_authenticity_jobs_updated_at();

ALTER TABLE public.authenticity_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.authenticity_results ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own authenticity jobs"
    ON public.authenticity_jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own authenticity jobs"
    ON public.authenticity_jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own authenticity jobs"
    ON public.authenticity_jobs FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own authenticity jobs"
    ON public.authenticity_jobs FOR DELETE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view own authenticity results"
    ON public.authenticity_results FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = authenticity_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own authenticity results"
    ON public.authenticity_results FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = authenticity_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can update own authenticity results"
    ON public.authenticity_results FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = authenticity_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can delete own authenticity results"
    ON public.authenticity_results FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = authenticity_results.document_id
            AND d.user_id = auth.uid()
        )
    );
