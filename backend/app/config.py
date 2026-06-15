import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _detect_tesseract_cmd() -> str:
    env_value = os.getenv("TESSERACT_CMD", "")
    if env_value:
        return env_value

    candidates = [
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path("/usr/bin/tesseract"),
        Path("/opt/homebrew/bin/tesseract"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return ""


def _detect_tessdata_prefix() -> str:
    env_value = os.getenv("TESSDATA_PREFIX", "")
    if env_value:
        return env_value

    project_tessdata = Path(__file__).resolve().parent.parent / "tessdata"
    if project_tessdata.exists() and any(project_tessdata.glob("*.traineddata")):
        return str(project_tessdata) + os.sep

    if settings_tesseract := _detect_tesseract_cmd():
        tessdata_dir = Path(settings_tesseract).parent / "tessdata"
        if tessdata_dir.exists():
            return str(tessdata_dir) + os.sep

    return ""


def _detect_poppler_path() -> str:
    env_value = os.getenv("POPPLER_PATH", "")
    if env_value:
        return env_value

    candidates = [
        Path(r"C:\Program Files\poppler\Library\bin"),
        Path("/usr/bin"),
        Path("/opt/homebrew/bin"),
    ]
    for candidate in candidates:
        if (candidate / "pdftoppm").exists() or (candidate / "pdftoppm.exe").exists():
            return str(candidate)

    winget_root = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    if winget_root.exists():
        for pdftoppm in winget_root.glob("**/Library/bin/pdftoppm.exe"):
            return str(pdftoppm.parent)

    return ""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    supabase_url: str
    supabase_service_role_key: str
    supabase_jwt_secret: str = ""
    cors_origins: str = "http://localhost:3000"
    storage_bucket: str = "uploads"
    max_upload_size_mb: int = 25

    # OCR configuration
    tesseract_cmd: str = _detect_tesseract_cmd()
    tessdata_prefix: str = _detect_tessdata_prefix()
    poppler_path: str = _detect_poppler_path()
    easyocr_languages: str = "en"
    ocr_dpi: int = 200
    ocr_gpu: bool = False
    ocr_temp_dir: str = "tmp/ocr"

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def easyocr_language_list(self) -> list[str]:
        return [lang.strip() for lang in self.easyocr_languages.split(",") if lang.strip()]

    @property
    def ocr_temp_path(self) -> Path:
        path = Path(self.ocr_temp_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def tesseract_path(self) -> str | None:
        return self.tesseract_cmd or None

    @property
    def poppler_bin_path(self) -> str | None:
        return self.poppler_path or None


settings = Settings()
