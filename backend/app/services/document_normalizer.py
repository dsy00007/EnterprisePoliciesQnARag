
import re


def clean_line(line):
    return re.sub(r"\s+", " ", line).strip()


def is_document_metadata(line):
    """Identify recurring Volvo policy header fields."""

    normalized = re.sub(r"\s+", "", line).lower()

    # Some header values are emitted as standalone lines.
    if normalized in {"policy", "leavepolicy"}:
        return True

    metadata_patterns = [
        "företag/companyname",
        "dokumenttyp/typeofdocument",
        "alllegalentitiesofvolvogroupinindia",
        "dokumentnamn/nameofdocument",
        "utgåva/issue",
        "regnr/reg.no.",
        "sida/page",
    ]

    return any(
        pattern in normalized
        for pattern in metadata_patterns
    )


def is_noise_line(line):
    """Filter non-content lines such as repeating headers and TOC rows."""

    compact = re.sub(r"\s+", " ", line).strip()
    lowered = compact.lower()

    if lowered == "table of contents":
        return True

    # Example: "Leave Policy 1 (6)"
    if re.match(r"^leave\s+policy\s+\d+\s*\(\d+\)$", lowered):
        return True

    # TOC rows with long leader dots and a page number.
    if re.search(r"\.{5,}\s*\d+$", compact):
        return True

    return False


def extract_page_paragraphs(page_text):
    """
    Extract paragraph blocks from one page while preserving boundaries.
    """

    paragraphs = []
    current_lines = []

    for raw_line in page_text.splitlines():
        line = clean_line(raw_line)

        if not line:
            if current_lines:
                paragraphs.append(" ".join(current_lines))
                current_lines = []
            continue

        if is_document_metadata(line) or is_noise_line(line):
            continue

        current_lines.append(line)

    if current_lines:
        paragraphs.append(" ".join(current_lines))

    return paragraphs


def should_join_pages(previous_text, next_text):
    if not previous_text or not next_text:
        return False

    # Previous paragraph appears finished.
    if previous_text.rstrip().endswith((".", "?", "!", ":", ";")):
        return False

    next_text = next_text.lstrip()

    if not next_text:
        return False

    # Avoid joining heading-like lines.
    if len(next_text) < 100 and next_text.upper() == next_text:
        return False

    # Join only likely continuation starts.
    continuation_starts = (
        "and ", "or ", "to ", "of ", "for ", "in ",
        "on ", "with ", "by ", "basis "
    )

    if next_text[0].islower():
        return True

    if next_text.lower().startswith(continuation_starts):
        return True

    return False


def normalize_document(pages):
    paragraphs = []

    for page in pages:
        page_number = page["page_number"]

        page_paragraphs = extract_page_paragraphs(page["text"])

        for paragraph_text in page_paragraphs:

            if (
                paragraphs
                and paragraphs[-1]["source_pages"][-1] != page_number
                and should_join_pages(
                    paragraphs[-1]["text"],
                    paragraph_text
                )
            ):
                paragraphs[-1]["text"] += " " + paragraph_text
                paragraphs[-1]["source_pages"].append(page_number)
            else:
                paragraphs.append({
                    "text": paragraph_text,
                    "source_pages": [page_number]
                })

    return paragraphs
