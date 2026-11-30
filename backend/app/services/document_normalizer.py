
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


def normalize_page_text(page_text):
    lines = [
        clean_line(line)
        for line in page_text.splitlines()
    ]

    # Remove empty lines and repeated document metadata
    return [
        line for line in lines
        if line and not is_document_metadata(line)
    ]


def should_join_pages(previous_text, next_text):
    if not previous_text or not next_text:
        return False

    # Previous paragraph appears unfinished.
    if previous_text.rstrip().endswith((".", "?", "!", ":", ";")):
        return False

    # Avoid joining headings.
    if len(next_text) < 100 and next_text.isupper():
        return False

    return True


def normalize_document(pages):
    paragraphs = []

    for page in pages:
        page_number = page["page_number"]

        lines = normalize_page_text(page["text"])

        if not lines:
            continue

        page_text = " ".join(lines)

        if paragraphs and should_join_pages(
            paragraphs[-1]["text"],
            page_text
        ):
            paragraphs[-1]["text"] += " " + page_text
            paragraphs[-1]["source_pages"].append(page_number)
        else:
            paragraphs.append({
                "text": page_text,
                "source_pages": [page_number]
            })

    return paragraphs
