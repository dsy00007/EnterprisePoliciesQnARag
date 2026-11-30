
def normalize_table(rows):
    """
    Create a normalized table representation.
    Preserve original row and column positions.
    Never modify raw extracted data.
    """

    normalized_rows = []

    for row_index, row in enumerate(rows):
        cells = []

        for column_index, value in enumerate(row):
            if value is None:
                cleaned_value = ""
            else:
                cleaned_value = " ".join(str(value).split())

            cells.append({
                "value": cleaned_value,
                "original_row": row_index,
                "original_column": column_index
            })

        if any(cell["value"] for cell in cells):
            normalized_rows.append({
                "original_row": row_index,
                "cells": cells
            })

    return normalized_rows


def table_to_text(normalized_rows):
    """
    Convert normalized table rows into readable text.
    Preserve cell positions and relationships.
    """

    output = []

    for row in normalized_rows:
        values = [
            cell["value"]
            for cell in row["cells"]
        ]

        non_empty = [
            f"Column {index + 1}: {value}"
            for index, value in enumerate(values)
            if value
        ]

        if non_empty:
            output.append(" | ".join(non_empty))

    return "\n".join(output)

