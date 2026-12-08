from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_IMAGE_BYTES = 4 * 1024 * 1024


def decode_qr(upload):
    data = upload.stream.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise ValueError("The QR image must be 4 MB or smaller.")
    try:
        with Image.open(BytesIO(data), formats=("PNG", "JPEG")) as image:
            if image.width * image.height > 8_000_000 or max(image.size) > 4096:
                raise ValueError("Use an image at most 4,096 pixels per side and 8 megapixels total.")
            if getattr(image, "n_frames", 1) != 1:
                raise ValueError("Upload a single-frame PNG or JPEG.")
            grayscale = np.array(ImageOps.exif_transpose(image).convert("L"))
        detector = cv2.QRCodeDetector()
        found, codes, _, _ = detector.detectAndDecodeMulti(grayscale)
        if found and len(codes) > 1:
            raise ValueError("More than one QR code was detected. Crop the image to one code and retry.")
        decoded = codes[0] if found and codes else ""
        if not decoded:
            decoded, _, _ = detector.detectAndDecode(grayscale)
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise ValueError("Upload a valid PNG or JPEG image.") from None
    except (cv2.error, UnicodeError):
        raise ValueError("The QR code could not be decoded as text.") from None
    if not decoded:
        raise ValueError("No readable QR code was found. Try a sharper image with a clear border.")
    return decoded
