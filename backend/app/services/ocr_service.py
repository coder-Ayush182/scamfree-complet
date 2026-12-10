"""
OCR Service
Extracts text from uploaded images using EasyOCR (primary) with Tesseract fallback.
Supports Hindi + English for Indian scam detection.
"""
import io
import numpy as np
from PIL import Image, UnidentifiedImageError
from typing import Optional


def extract_text_from_image(image_bytes: bytes) -> str:
    """
    Extract text from image bytes.
    Tries EasyOCR first (better Hindi/multilingual support),
    falls back to pytesseract if easyocr is unavailable.
    """
    try:
        image = _preprocess_image(image_bytes)
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        return ""

    # Try EasyOCR
    easyocr_text = (_easyocr_extract(image) or "").strip()
    if len(easyocr_text) > 10:
        return easyocr_text

    # Fallback: pytesseract
    return (_tesseract_extract(image) or "").strip() or easyocr_text


def _preprocess_image(image_bytes: bytes) -> Image.Image:
    """Denoise, deskew, convert to grayscale for better OCR accuracy."""
    with Image.open(io.BytesIO(image_bytes)) as source:
        image = source.convert("L")

    try:
        import cv2
    except ImportError:
        return image
    gray = np.asarray(image)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
    )
    return Image.fromarray(thresh)


def _easyocr_extract(image: Image.Image) -> Optional[str]:
    try:
        import easyocr
        import numpy as np

        reader = easyocr.Reader(["en", "hi"], gpu=False, verbose=False)
        img_array = np.array(image)
        results = reader.readtext(img_array, detail=0, paragraph=True)
        return " ".join(results)
    except ImportError:
        return None
    except Exception as e:
        print(f"EasyOCR error: {e}")
        return None


def _tesseract_extract(image: Image.Image) -> Optional[str]:
    try:
        import pytesseract
        # lang=eng+hin for Hindi+English
        text = pytesseract.image_to_string(image, lang="eng+hin")
        return text
    except ImportError:
        return None
    except Exception as e:
        print(f"Tesseract error: {e}")
        return None


def decode_qr_code(image_bytes: bytes) -> Optional[str]:
    """Decode QR code from image bytes. Returns decoded string or None."""
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            gray = np.asarray(image.convert("L"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError):
        return None

    try:
        from pyzbar.pyzbar import decode as pyzbar_decode

        decoded = pyzbar_decode(gray)
        if decoded:
            return decoded[0].data.decode("utf-8")
    except ImportError:
        pass
    except Exception as e:
        print(f"pyzbar error: {e}")

    # OpenCV QR fallback
    try:
        import cv2

        qr = cv2.QRCodeDetector()
        value, _, _ = qr.detectAndDecode(gray)
        return value if value else None
    except Exception as e:
        print(f"OpenCV QR error: {e}")

    return None
