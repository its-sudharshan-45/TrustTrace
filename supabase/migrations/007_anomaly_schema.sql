-- TrustTrace Phase 3B: Metadata & Content Anomaly Detection

CREATE TABLE IF NOT EXISTS public.anomaly_jobs (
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

CREATE TABLE IF NOT EXISTS public.anomaly_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    job_id UUID NOT NULL UNIQUE REFERENCES public.anomaly_jobs(id) ON DELETE CASCADE,
    anomaly_score NUMERIC(8, 6) NOT NULL DEFAULT 0,
    severity_level TEXT NOT NULL DEFAULT 'low'
        CHECK (severity_level IN ('low', 'medium', 'high', 'critical')),
    anomaly_count INT NOT NULL DEFAULT 0,
    anomalies_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_anomaly_jobs_document_id
    ON public.anomaly_jobs(document_id);
CREATE INDEX IF NOT EXISTS idx_anomaly_jobs_user_id
    ON public.anomaly_jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_anomaly_jobs_status
    ON public.anomaly_jobs(status);
CREATE INDEX IF NOT EXISTS idx_anomaly_results_document_id
    ON public.anomaly_results(document_id);
CREATE INDEX IF NOT EXISTS idx_anomaly_results_job_id
    ON public.anomaly_results(job_id);

CREATE OR REPLACE FUNCTION public.set_anomaly_jobs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS anomaly_jobs_updated_at ON public.anomaly_jobs;
CREATE TRIGGER anomaly_jobs_updated_at
    BEFORE UPDATE ON public.anomaly_jobs
    FOR EACH ROW EXECUTE FUNCTION public.set_anomaly_jobs_updated_at();

ALTER TABLE public.anomaly_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.anomaly_results ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own anomaly jobs"
    ON public.anomaly_jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own anomaly jobs"
    ON public.anomaly_jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own anomaly jobs"
    ON public.anomaly_jobs FOR UPDATE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can delete own anomaly jobs"
    ON public.anomaly_jobs FOR DELETE
    USING (auth.uid() = user_id);

CREATE POLICY "Users can view own anomaly results"
    ON public.anomaly_results FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = anomaly_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own anomaly results"
    ON public.anomaly_results FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = anomaly_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can update own anomaly results"
    ON public.anomaly_results FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = anomaly_results.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can delete own anomaly results"
    ON public.anomaly_results FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = anomaly_results.document_id
            AND d.user_id = auth.uid()
        )
    );
