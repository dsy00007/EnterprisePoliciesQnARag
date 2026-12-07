
from app.core.observability import observe_if_configured, update_current_span


@observe_if_configured(name="build_document", as_type="chain", capture_input=False, capture_output=False)
def build_document(processed):
    """
    Convert PDF processing output into a structured document.
    Preserve source page references and raw table information.
    """

    update_current_span(
        input={
            "page_count": processed["total_pages"],
            "paragraph_count": len(processed["normalized_paragraphs"]),
            "table_count": len(processed["tables"]),
        }
    )

    document = {
        "document_id": processed["document_name"],
        "document_name": processed["document_name"],
        "total_pages": processed["total_pages"],
        "content": []
    }

    # Add extracted paragraphs
    for index, paragraph in enumerate(
        processed["normalized_paragraphs"], start=1
    ):
        document["content"].append({
            "element_id": f"paragraph-{index}",
            "element_type": "paragraph",
            "text": paragraph["text"],
            "source_pages": paragraph["source_pages"]
        })

    # Add extracted tables
    for table in processed["tables"]:
        document["content"].append({
            "element_id": table["table_id"],
            "element_type": "table",
            "classification": table["classification"],
            "raw_rows": table["raw_rows"],
            "normalized_rows": table["normalized_rows"],
            "source_pages": [table["page_number"]]
        })

    update_current_span(
        output={"element_count": len(document["content"])},
    )
    return document
