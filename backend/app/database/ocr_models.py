# OCR processing models and constants

OCR_JOB_STATUSES = ("pending", "processing", "completed", "failed")
OCR_ENGINES = ("easyocr", "tesseract", "hybrid")

SUPPORTED_OCR_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
}
