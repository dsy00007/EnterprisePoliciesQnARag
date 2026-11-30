from pathlib import Path
import sys

try:
    from app.services.table_normalizer import normalize_table
except ModuleNotFoundError:
    backend_root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(backend_root))
    from app.services.table_normalizer import normalize_table


def test_normalize_rasic_table():

    raw_rows = [
        ["R=Responsibility;", None, None, None,
         "A=Approver;S=Support;I=", None, None,
         "Information;C=Consult", None, None],

        ["", "", "Activities", "", "Employee", "",
         "Manager", "", "PeopleOps", ""],

        ["", "", "", "", "", "", "", "", "", ""],

        ["", "CreditofLeave", None, "", "-", "",
         "-", "", "R", ""],

        ["", "", "", "", "", "", "", "", "", ""],

        ["", "ApplyingLeave", None, "", "R", "",
         "I", "", "-", ""],

        ["", "", "", "", "", "", "", "", "", ""],

        ["", "ApprovalofLeave", None, "", "-", "",
         "A", "", "-", ""],
    ]

    normalized_rows = normalize_table(raw_rows)

    assert len(normalized_rows) == 5
    assert all("original_row" in row for row in normalized_rows)
    assert all("cells" in row for row in normalized_rows)
    assert all(isinstance(row["cells"], list) for row in normalized_rows)

    # Verify row lineage is preserved after dropping empty rows.
    assert [row["original_row"] for row in normalized_rows] == [0, 1, 3, 5, 7]

    normalized_text = " ".join(
        str(cell["value"])
        for row in normalized_rows
        for cell in row["cells"]
        if cell["value"]
    )

    assert "CreditofLeave" in normalized_text
    assert "ApplyingLeave" in normalized_text
    assert "ApprovalofLeave" in normalized_text

    assert len(raw_rows) == 8  # Original data remains unchanged

    print("PASS: RASIC table normalization")


if __name__ == "__main__":
    test_normalize_rasic_table()