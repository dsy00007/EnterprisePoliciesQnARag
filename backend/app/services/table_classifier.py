
import re


def normalize(value):
    """Normalize text for rule-based classification."""
    if value is None:
        return ""

    return re.sub(r"\s+", "", str(value)).lower()


def classify_candidate(rows):
    """
    Classify a detected PDF region.

    This is an initial heuristic classifier.
    It does not alter or discard the original rows.
    """

    if not rows:
        return "unknown"

    normalized_rows = [
        [normalize(cell) for cell in row]
        for row in rows
    ]

    all_text = " ".join(
        cell
        for row in normalized_rows
        for cell in row
    )

    # 1. Document metadata
    metadata_keywords = [
        "företag",
        "companyname",
        "dokumenttyp",
        "typeofdocument",
        "dokumentnamn",
        "nameofdocument",
        "regnr",
        "issuer",
        "infoklass",
        "sida/page",
    ]

    if any(keyword in all_text for keyword in metadata_keywords):
        return "document_metadata"

    # 2. Table of contents
    if "tableofcontents" in all_text:
        return "table_of_contents"

    # 3. Identify likely business-table headers
    first_row = set(normalized_rows[0])
    # Some tables have a legend before their actual column headers.
    first_three_rows = set(
        cell
        for row in normalized_rows[:3]
        for cell in row
    )

    if (
        "activities" in first_three_rows
        and "employee" in first_three_rows
        and (
            "manager" in first_three_rows
            or "peopleops" in first_three_rows
            or "reportingmanager" in first_three_rows
        )
    ):
        return "business_table"
    business_headers = [
        {"items", "descriptions"},
        {"activities", "employee"},
        {"date", "version"},
        {"date", "version", "author", "approval"},
    ]

    if any(
        header.issubset(first_row)
        for header in business_headers
    ):
        return "business_table"

    # 4. Glossary / key-value structure
    if len(rows) >= 5 and len(rows[0]) == 2:

        first_column = [
            row[0] for row in normalized_rows if row
        ]

        second_column = [
            row[1] for row in normalized_rows if len(row) > 1
        ]

        short_keys = sum(
            len(value) <= 30 for value in first_column
        )

        descriptive_values = sum(
            len(value) > 10 for value in second_column
        )

        if (
            short_keys >= len(first_column) * 0.7
            and descriptive_values >= len(second_column) * 0.7
        ):
            return "glossary"

    # 5. One-column content is not automatically a table
    if len(rows[0]) <= 1:
        return "paragraph_or_list"

    # 6. Conservative fallback
    return "unknown"


if __name__ == "__main__":

    test_cases = [
        (
            "Superannuation Page 2",
            [
                ["Items", "Descriptions"],
                ["Last Working Day", "Retirement date information"],
            ],
            "business_table",
        ),
        (
            "Superannuation Page 3 RASIC",
            [
                ["Activities", "Employee", "Manager", "HRBP"],
                ["Initiation", "I", "I", "S"],
            ],
            "business_table",
        ),
        (
            "Leave Policy Page 2 Glossary",
            [
                ["CL", "Contingency Leave"],
                ["PCL", "Primary Caregiver Leave"],
                ["EPCL", "Extended Primary Caregiver Leave"],
                ["HRBP", "HR Business Partner"],
                ["P&C", "People and Culture"],
            ],
            "glossary",
        ),
        (
            "Superannuation Page 1 Metadata",
            [
                ["Company name", "Document type"],
                ["Volvo Group India", "Policy"],
            ],
            "document_metadata",
        ),
    ]

    for name, rows, expected in test_cases:
        actual = classify_candidate(rows)

        status = "PASS" if actual == expected else "FAIL"

        print(
            f"{status}: {name} | "
            f"Expected={expected}, Actual={actual}"
        )
