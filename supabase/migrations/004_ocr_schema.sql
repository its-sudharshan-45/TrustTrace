-- TrustTrace Phase 2 prep: OCR processing tables

-- OCR job tracking (one job per document OCR run)
CREATE TABLE IF NOT EXISTS public.ocr_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES public.users(id) ON DELETE CASCADE,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    engine TEXT NOT NULL DEFAULT 'easyocr'
        CHECK (engine IN ('easyocr', 'tesseract', 'hybrid')),
    total_pages INT NOT NULL DEFAULT 1,
    processed_pages INT NOT NULL DEFAULT 0,
    error_message TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Per-page OCR extraction results
CREATE TABLE IF NOT EXISTS public.ocr_pages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    job_id UUID NOT NULL REFERENCES public.ocr_jobs(id) ON DELETE CASCADE,
    document_id UUID NOT NULL REFERENCES public.documents(id) ON DELETE CASCADE,
    page_number INT NOT NULL CHECK (page_number >= 1),
    extracted_text TEXT NOT NULL DEFAULT '',
    confidence_score NUMERIC(6, 4),
    word_count INT NOT NULL DEFAULT 0,
    engine TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (job_id, page_number)
);

-- Granular text blocks / lines with bounding boxes
CREATE TABLE IF NOT EXISTS public.ocr_text_blocks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    page_id UUID NOT NULL REFERENCES public.ocr_pages(id) ON DELETE CASCADE,
    block_index INT NOT NULL CHECK (block_index >= 0),
    text TEXT NOT NULL,
    confidence NUMERIC(6, 4),
    bbox JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (page_id, block_index)
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_ocr_jobs_document_id ON public.ocr_jobs(document_id);
CREATE INDEX IF NOT EXISTS idx_ocr_jobs_user_id ON public.ocr_jobs(user_id);
CREATE INDEX IF NOT EXISTS idx_ocr_jobs_status ON public.ocr_jobs(status);
CREATE INDEX IF NOT EXISTS idx_ocr_pages_job_id ON public.ocr_pages(job_id);
CREATE INDEX IF NOT EXISTS idx_ocr_pages_document_id ON public.ocr_pages(document_id);
CREATE INDEX IF NOT EXISTS idx_ocr_text_blocks_page_id ON public.ocr_text_blocks(page_id);

-- Auto-update updated_at on ocr_jobs
CREATE OR REPLACE FUNCTION public.set_ocr_jobs_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS ocr_jobs_updated_at ON public.ocr_jobs;
CREATE TRIGGER ocr_jobs_updated_at
    BEFORE UPDATE ON public.ocr_jobs
    FOR EACH ROW EXECUTE FUNCTION public.set_ocr_jobs_updated_at();

-- Row Level Security
ALTER TABLE public.ocr_jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ocr_pages ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.ocr_text_blocks ENABLE ROW LEVEL SECURITY;

-- ocr_jobs policies
CREATE POLICY "Users can view own ocr jobs"
    ON public.ocr_jobs FOR SELECT
    USING (auth.uid() = user_id);

CREATE POLICY "Users can insert own ocr jobs"
    ON public.ocr_jobs FOR INSERT
    WITH CHECK (auth.uid() = user_id);

CREATE POLICY "Users can update own ocr jobs"
    ON public.ocr_jobs FOR UPDATE
    USING (auth.uid() = user_id);

-- ocr_pages policies (via document ownership)
CREATE POLICY "Users can view own ocr pages"
    ON public.ocr_pages FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = ocr_pages.document_id AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own ocr pages"
    ON public.ocr_pages FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = ocr_pages.document_id AND d.user_id = auth.uid()
        )
    );

-- ocr_text_blocks policies (via page -> document ownership)
CREATE POLICY "Users can view own ocr text blocks"
    ON public.ocr_text_blocks FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.ocr_pages p
            JOIN public.documents d ON d.id = p.document_id
            WHERE p.id = ocr_text_blocks.page_id AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own ocr text blocks"
    ON public.ocr_text_blocks FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.ocr_pages p
            JOIN public.documents d ON d.id = p.document_id
            WHERE p.id = ocr_text_blocks.page_id AND d.user_id = auth.uid()
        )
    );
