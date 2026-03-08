from pdf2image import convert_from_path
from typing import List
from PIL import Image


def pdf_to_images(pdf_path: str, dpi: int = 150) -> List[Image.Image]:
    """Convert a PDF file into a list of PIL page images.

    Parameters
    ----------
    pdf_path:
        Path to the PDF file.
    dpi:
        A moderate value keeps OCR accurate enough
        without making processing unnecessarily slow.
    """

    return convert_from_path(pdf_path, dpi=dpi)