import os
import shutil
import subprocess
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SCREENSHOTS = 3
MAX_SCREENSHOT_BYTES = 3 * 1024 * 1024


def extract_screenshots(uploads):
    files = [upload for upload in uploads if upload.filename]
    if not 1 <= len(files) <= MAX_SCREENSHOTS:
        raise ValueError("Choose between one and three PNG or JPEG screenshots.")
    extracted = []
    for index, upload in enumerate(files, 1):
        try:
            text = _read_screenshot(upload)
        except ValueError as error:
            raise ValueError(f"Screenshot {index}: {error}") from None
        extracted.append(f"[Screenshot {index}]\n{text[:6000]}" if text else
                         f"[Screenshot {index}: no text recognized]")
    return "\n\n".join(extracted)


def _read_screenshot(upload):
    data = upload.stream.read(MAX_SCREENSHOT_BYTES + 1)
    if len(data) > MAX_SCREENSHOT_BYTES:
        raise ValueError("Image must be 3 MB or smaller.")
    try:
        with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as image:
            if max(image.size) > 4096 or image.width * image.height > 8_000_000:
                raise ValueError("Use at most 4,096 pixels per side and 8 megapixels total.")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Upload a single-frame screenshot.")
            png = BytesIO()
            ImageOps.exif_transpose(image).convert("L").save(png, format="PNG")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise ValueError("Upload a valid PNG or JPEG image.") from None
    executable = os.getenv("TESSERACT_CMD", "").strip() or shutil.which("tesseract")
    if not executable:
        raise ValueError("Tesseract is unavailable. Install it or set TESSERACT_CMD in .env.")
    try:
        result = subprocess.run(
            [executable, "stdin", "stdout", "-l", os.getenv("TESSERACT_LANG", "").strip() or "eng", "--psm", "6"],
            input=png.getvalue(), capture_output=True, timeout=12, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired:
        raise ValueError("OCR took too long. Try a smaller crop.") from None
    except (OSError, subprocess.CalledProcessError):
        raise ValueError("OCR failed. Check the Tesseract path and installed language data.") from None
    return result.stdout.decode("utf-8", errors="replace").strip()
