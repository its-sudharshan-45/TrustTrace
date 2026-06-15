-- TrustTrace Phase 2B: Document Metadata Intelligence

CREATE TABLE IF NOT EXISTS public.document_metadata (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL UNIQUE REFERENCES public.documents(id) ON DELETE CASCADE,
    metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    metadata_type TEXT NOT NULL CHECK (metadata_type IN ('pdf', 'image')),
    metadata_status TEXT NOT NULL DEFAULT 'processing'
        CHECK (metadata_status IN ('processing', 'completed', 'failed')),
    error_message TEXT,
    extracted_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_document_metadata_document_id
    ON public.document_metadata(document_id);
CREATE INDEX IF NOT EXISTS idx_document_metadata_status
    ON public.document_metadata(metadata_status);

CREATE OR REPLACE FUNCTION public.set_document_metadata_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS document_metadata_updated_at ON public.document_metadata;
CREATE TRIGGER document_metadata_updated_at
    BEFORE UPDATE ON public.document_metadata
    FOR EACH ROW EXECUTE FUNCTION public.set_document_metadata_updated_at();

ALTER TABLE public.document_metadata ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view own document metadata"
    ON public.document_metadata FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = document_metadata.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can insert own document metadata"
    ON public.document_metadata FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = document_metadata.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can update own document metadata"
    ON public.document_metadata FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = document_metadata.document_id
            AND d.user_id = auth.uid()
        )
    );

CREATE POLICY "Users can delete own document metadata"
    ON public.document_metadata FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM public.documents d
            WHERE d.id = document_metadata.document_id
            AND d.user_id = auth.uid()
        )
    );
