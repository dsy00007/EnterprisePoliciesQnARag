
from pathlib import Path
import sys

try:
    from app.services.document_normalizer import normalize_document
except ModuleNotFoundError:
    backend_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_root))
    from app.services.document_normalizer import normalize_document


def test_leave_policy_continuation():

    pages = [
        {
            "page_number": 2,
            "text": """
            In case of separation for any reason whatsoever,
            leave would be calculated on pro-rata
            """
        },
        {
            "page_number": 3,
            "text": """
            Företag/Company name
            Dokumenttyp/Type of document
            All Legal Entities of Volvo Group in India
            Policy

            Dokumentnamn/Name of document
            Leave Policy

            basis till the last day of employment.
            """
        }
    ]

    result = normalize_document(pages)

    print(result)

    assert any(
        "pro-rata basis till the last day of employment"
        in paragraph["text"]
        for paragraph in result
    )

    assert any(
        paragraph["source_pages"] == [2, 3]
        for paragraph in result
    )

    print("PASS: Leave Policy cross-page continuation")


if __name__ == "__main__":
    test_leave_policy_continuation()