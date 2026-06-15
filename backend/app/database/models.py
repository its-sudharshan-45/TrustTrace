from datetime import datetime
from typing import Literal

DocumentStatus = Literal["uploaded", "processing", "completed", "failed"]

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
}

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg"}
