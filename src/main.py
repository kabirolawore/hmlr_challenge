"""
------------------------------------------------------------------------
------------------------------------------------------------------------
main.py – Entry point for the HMLR planning document processing pipeline.

This script orchestrates the full pipeline:
    1. Accept a PDF file or directory of PDFs via the command line.
    2. Convert each PDF page to an image.
    3. Extract text from each image using OCR.
    4. Classify each page into a document type.
    5. Extract application numbers and applicant names from the text.
    6. Write results to a CSV file.

Usage
-----
Single PDF:
    python src/main.py --input data/raw/anonymised_1.pdf

Directory of PDFs:
    python src/main.py --input data/raw/ --output outputs/result.csv
----------------------------------------------------------------------
----------------------------------------------------------------------
"""

import os
import argparse
import pandas as pd

from pdf_utils import pdf_to_images
from ocr_utils import image_to_text
from classify import PageClassifier
from extract import extract_application_numbers, extract_applicant_names


def process_pdf(pdf_path: str) -> pd.DataFrame:
    images = pdf_to_images(pdf_path)
    classifier = PageClassifier()
    records = []

    for page_num, image in enumerate(images, start=1):
        text = image_to_text(image)

        page_type = classifier.classify(text)
        application_numbers = extract_application_numbers(text)
        applicant_names = extract_applicant_names(text)

        records.append(
            {
                "Page": page_num,
                "Doc Class": page_type,
                "Application Numbers": "; ".join(application_numbers),
                "Applicant Names": "; ".join(applicant_names),
                # "ocr_text": text,
            }
        )

    return pd.DataFrame(records)


def get_pdf_files(input_path: str) -> list[str]:
    if os.path.isfile(input_path):
        if input_path.lower().endswith(".pdf"):
            return [input_path]
        raise ValueError(f"Input file is not a PDF: {input_path}")

    if os.path.isdir(input_path):
        pdf_files = [
            os.path.join(input_path, f)
            for f in os.listdir(input_path)
            if f.lower().endswith(".pdf")
        ]
        if not pdf_files:
            raise ValueError(f"No PDF files found in directory: {input_path}")
        return sorted(pdf_files)

    raise ValueError(f"Input path does not exist: {input_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input",
        required=True,
        help="Path to a PDF file or a folder containing PDF files",
    )
    parser.add_argument(
        "--output",
        default="outputs/result.csv",
        help="Path to output CSV",
    )
    args = parser.parse_args()

    pdf_files = get_pdf_files(args.input)

    all_dfs = []
    for pdf_file in pdf_files:
        df = process_pdf(pdf_file)
        all_dfs.append(df)

    final_df = pd.concat(all_dfs, ignore_index=True)

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    final_df.to_csv(args.output, index=False)

    print(f"Saved results to {args.output}")


if __name__ == "__main__":
    main()