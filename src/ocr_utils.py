import pytesseract
from PIL import Image
from utils import normalise_whitespace


def image_to_text(image: Image.Image) -> str:
    """
    Extract OCR text from a PIL image using Tesseract.
    """
    raw_text = pytesseract.image_to_string(image, lang="eng")
    return normalise_whitespace(raw_text)