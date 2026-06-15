"""Generate sample files for local OCR verification."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"
SAMPLE_IMAGE = SAMPLES_DIR / "sample.png"
SAMPLE_PDF = SAMPLES_DIR / "sample.pdf"
SAMPLE_TEXT = "TrustTrace OCR Test 12345"


def _get_font(size: int = 36) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "arial.ttf",
        "Arial.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def create_sample_image(path: Path = SAMPLE_IMAGE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    image = Image.new("RGB", (900, 240), color=(255, 255, 255))
    draw = ImageDraw.Draw(image)
    font = _get_font()
    draw.text((40, 90), SAMPLE_TEXT, fill=(0, 0, 0), font=font)
    image.save(path, format="PNG")
    return path


def create_sample_pdf(path: Path = SAMPLE_PDF) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)

    # Minimal valid PDF with visible text in content stream
    pdf_content = f"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]
   /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>
endobj
4 0 obj
<< /Length 68 >>
stream
BT /F1 28 Tf 72 700 Td ({SAMPLE_TEXT}) Tj ET
endstream
endobj
5 0 obj
<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>
endobj
xref
0 6
0000000000 65535 f 
0000000010 00000 n 
0000000060 00000 n 
0000000117 00000 n 
0000000270 00000 n 
0000000390 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
470
%%EOF
"""
    path.write_text(pdf_content, encoding="latin-1")
    return path


def ensure_samples() -> tuple[Path, Path]:
    image_path = create_sample_image()
    pdf_path = create_sample_pdf()
    return image_path, pdf_path


if __name__ == "__main__":
    image, pdf = ensure_samples()
    print(f"Created sample image: {image}")
    print(f"Created sample PDF:   {pdf}")
