"""
-------------------------------------------------------------------------------
-------------------------------------------------------------------------------
extract.py - Entity extraction for planning permission documents.

Extracts two types of structured information from OCR-derived page text:

1. **Application numbers** - unique identifiers assigned to each planning
    application by the local authority. Two formats are handled:

    - ``P/YY/NNNN``    e.g. ``P/00/0759``  (alphanumeric, appears anywhere)
    - ``YY/AA/NNNN``   e.g. ``02/80/1609`` (numeric-only, accepted only when
    preceded by an explicit label such as "Application No." or "Application Number.
    " to avoid false-positive matches against dates or telephone numbers)

2. **Applicant names** - the individual or company that submitted the planning
    application. Names are matched using a hierarchy of context patterns
    (most specific first) and filtered against a blacklist of known
    institutional phrases that share the same surface form as real names.
---------------------------------------------------------------------------------
--------------------------------------------------------------------------------
    """

import re
from typing import List


def _normalise_text(text: str) -> str:
    text = text.replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Application number patterns
# ---------------------------------------------------------------------------

# Always valid anywhere on page
P_FORMAT = re.compile(r"\b[Pp]/\d{2}/\d{4}\b")

# Valid only when preceded by application-number labels
LABELED_YY_FORMAT = re.compile(
    r"(?:application\s*(?:number|no\.?))\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)

# Optional OCR-tolerant variant if needed later
LABELED_YY_FORMAT_OCR = re.compile(
    r"(?:application\s*(?:number|nurnber|numher|no\.?))\s*[:\-]?\s*(\d{2}/\d{2}/\d{4})",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Applicant name patterns
# ---------------------------------------------------------------------------

TITLE_PREFIX = r"(?:Mr|Mrs|Ms|Miss|Dr|Prof)\.?"
COUPLE_PREFIX = r"(?:Mr\.?\s*&\s*Mrs\.?|Mr\.?\s+and\s+Mrs\.?)"
PERSON_PREFIX = rf"(?:{COUPLE_PREFIX}|{TITLE_PREFIX})"

INITIAL = r"(?:[A-Z]\.?)"
# INITIAL_BLOCK = rf"(?:{INITIAL}(?:\s*{INITIAL}){{0,3}})"
INITIAL_BLOCK = r"(?:[A-Z]\.?(?:\s*[A-Z]\.?){0,3}|[A-Z]{2,4})"
NAME_WORD = r"(?:[A-Z][a-zA-Z'\-]+)"
SURNAME_BLOCK = rf"(?:{NAME_WORD}(?:\s+{NAME_WORD}){{0,3}})"

PERSON_NAME = rf"{PERSON_PREFIX}\s+(?:{INITIAL_BLOCK}\s+)?{SURNAME_BLOCK}"

GRANTED_TO_PATTERN = re.compile(
    rf"granted\s+to\s+({PERSON_NAME})",
    re.IGNORECASE,
)

APPLICANT_INLINE_PATTERN = re.compile(
    rf"applicants?\s*:\s*({PERSON_NAME})",
    re.IGNORECASE,
)

APPLICANT_BLOCK_PATTERN = re.compile(
    rf"applicants?\s*[:\s]*\n+\s*({PERSON_NAME})",
    re.IGNORECASE,
)

APPLICATION_BY_PATTERN = re.compile(
    rf"application\s+by\s*[:\-]?\s*({PERSON_NAME})",
    re.IGNORECASE,
)

TITLED_NAME_PATTERN = re.compile(
    r"\b((?:Mr|Mrs|Ms|Miss|Dr|Prof)\.?\s+[A-Z][A-Za-z\s\.']{1,40})\b",
    re.IGNORECASE,
)

NAME_BLACKLIST = {
    "Planning Permission",
    "Town Hall",
    "Council Offices",
    "District Council",
    "Borough Council",
    "Secretary Of State",
    "Director Of Planning",
    "Local Planning Authority",
    "North Devon",
    "London Borough",
    "Development Control",
}

NAME_PATTERNS = [
    GRANTED_TO_PATTERN,
    APPLICANT_BLOCK_PATTERN,
    APPLICANT_INLINE_PATTERN,
    APPLICATION_BY_PATTERN,
    TITLED_NAME_PATTERN,
]


def _normalise_name(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip(" ,.;:")


def _is_blacklisted(name: str) -> bool:
    return any(bl.lower() in name.lower() for bl in NAME_BLACKLIST)


def extract_application_numbers(text: str) -> List[str]:
    """
    Extract planning application numbers.

    Rules:
    - P/YY/NNNN can appear anywhere
    - YY/AA/NNNN is only accepted when preceded by an application-number label
    """
    text = _normalise_text(text)
    found = []

    # 1. Capture all P/YY/NNNN references anywhere
    for match in P_FORMAT.finditer(text):
        candidate = match.group(0)
        if candidate not in found:
            found.append(candidate)

    # 2. Capture YY/AA/NNNN only in labeled context
    for pattern in (LABELED_YY_FORMAT, LABELED_YY_FORMAT_OCR):
        for match in pattern.finditer(text):
            candidate = match.group(1)
            if candidate not in found:
                found.append(candidate)

    return found


def extract_applicant_names(text: str) -> List[str]:
    text = _normalise_text(text)
    candidates = []

    for pattern in NAME_PATTERNS:
        for match in pattern.finditer(text):
            name = _normalise_name(match.group(1))
            if len(name.split()) >= 2 and not _is_blacklisted(name):
                if name not in candidates:
                    candidates.append(name)

    return candidates