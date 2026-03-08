# HMLR Planning Document Pipeline

A Python pipeline that processes scanned PDFs of historical UK planning
decision notices. For each page it:

1. Classifies the page into a document type
2. Extracts any Application Numbers
3. Extracts any Applicant Names

Results are written to a CSV file - *result.csv* .

---

## How it works

Because the PDFs are scanned images (no embedded text layer), the pipeline
follows this sequence for every page:

```
PDF → Page Images                pdf_utils.py   (pdf2image)
    → OCR Text                   ocr_utils.py   (Tesseract)
    → Classification             classify.py    (Faceook BART zero-shot)
    → Named Entity Extraction    extract.py     (regex with context anchoring)
    → CSV Output                 main.py        (pandas)
```

### Classification strategy

Classification uses a **two-stage hybrid approach**:

- **Stage 1 – Rule-based (fast path):** keyword rules are checked first.
  Each rule requires a specific set of phrases to all be present. This
  handles the majority of documents instantly with no model inference.
- **Stage 2 – Transformer fallback:** if no rule matches, the page text is
  passed to `facebook/bart-large-mnli` for zero-shot classification against
  the five candidate document-type labels.

### Recognised document classes

`Planning_Register` - Local Land Charges Register Entry
`Approval_Notice` - Notice of Approval (any variant)
`Conditional_Planning_Permission` - Grant of Conditional Planning Permission
`Other` - Unrecognised or ambiguous page

---

## Project structure

```
hmlr_challenge/
├── src/
│   ├── main.py          # Entry point: CLI, pipeline orchestration, CSV output
│   ├── pdf_utils.py     # PDF → PIL Image conversion
│   ├── ocr_utils.py     # PIL Image → OCR text (Tesseract)
│   ├── classify.py      # Page classification (rules + BART)
│   ├── extract.py       # Application number and applicant name extraction
│   └── utils.py         # Shared whitespace normalisation helpers
├── data/
│   └── raw/             # Place input PDF files here
├── outputs/
│   └── result.csv       # Pipeline output (auto-created)
├── requirements.txt
└── README.md
```

---

## Installation

### 1 — System dependencies

Tesseract OCR and Poppler must be installed before the Python packages:

```bash
# Ubuntu / Debian
sudo apt install tesseract-ocr poppler-utils

# macOS (Homebrew)
brew install tesseract poppler
```

### 2 — Python dependencies

```bash
pip install -r requirements.txt
```

> **Note:** `transformers` will download the `facebook/bart-large-mnli` model
> on first run. Subsequent runs use the locally cached weights.
> An internet connection is required for this initial download.

---

## How to run

### Custom output path

```bash
python src/main.py --input data/raw/anonymised_1.pdf --output outputs/my_results.csv
```
Or test any pdf file in folder directly without specifying

```bash
python src/main.py --input data/raw --output outputs/my_results.csv
```

The output directory is created automatically if it does not exist.

---

## Output format

The output CSV has one row per page:

`Page` - 1-based page number within the source PDF |
`Doc Class` - Classified document type (see table above) |
`Application Numbers` - Semicolon-separated application numbers, or empty |
`Applicant Names` - Semicolon-separated applicant names, or empty |

Example output from `anonymised_1.pdf`:

```
Page, Doc Class,                        Application Numbers,     Applicant Names
1,    Planning_Register,                02/80/1609; 02/81/1237,  Mrs. J.MDoe
2,    Approval_Notice,                  P/00/0759,               Mr M Dale
3,    Conditional_Planning_Permission,                         
4,    Approval_Notice,                  P/98/0964; P/96/0900,    Mrs AM Stephens
```

---

## Notes on OCR quality

Scan quality varies across document vintages:

- **Modern documents (post-1990)** are typically clear; Tesseract achieves
  better character accuracy.
- **Older documents (1970s–80s)** have lower contrast, background  noise, 
  and faded print.

Decreased the `dpi` parameter in `pdf_utils.py` to 150 improves accuracy.