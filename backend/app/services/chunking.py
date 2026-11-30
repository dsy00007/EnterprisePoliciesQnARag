
import tiktoken
from pathlib import Path
import sys

try:
    from app.services.table_normalizer import table_to_text
except ModuleNotFoundError:
    backend_root = Path(__file__).resolve().parents[2]
    sys.path.insert(0, str(backend_root))
    from app.services.table_normalizer import table_to_text


class DocumentChunker:

    def __init__(
        self,
        target_tokens=500,
        max_tokens=700,
        overlap_tokens=75,
        encoding_name="cl100k_base"
    ):
        self.target_tokens = target_tokens
        self.max_tokens = max_tokens
        self.overlap_tokens = overlap_tokens
        self.encoder = tiktoken.get_encoding(encoding_name)

    def count_tokens(self, text):
        return len(self.encoder.encode(text))

    def split_text(self, text, max_tokens):
        """
        Split oversized text without exceeding the token limit.
        """
        tokens = self.encoder.encode(text)

        parts = []

        for start in range(0, len(tokens), max_tokens):
            piece = tokens[start:start + max_tokens]
            parts.append(self.encoder.decode(piece))

        return parts

    def create_chunks(self, document):

        chunks = []
        current_text = ""
        current_pages = set()
        chunk_number = 1

        def save_chunk(text, pages, element_type):
            nonlocal chunk_number

            if not text.strip():
                return

            chunks.append({
                "chunk_id": (
                    f"{document['document_id']}-chunk-{chunk_number}"
                ),
                "document_id": document["document_id"],
                "document_name": document["document_name"],
                "content": text.strip(),
                "content_type": element_type,
                "source_pages": sorted(pages)
            })

            chunk_number += 1

        for element in document["content"]:

            element_type = element["element_type"]

            if element_type == "paragraph":
                text = element["text"].strip()

            elif element_type == "table":
                classification = element["classification"]

                if classification in (
                    "document_metadata",
                    "table_of_contents"
                ):
                    continue

                if classification == "unknown":
                    continue

                text = table_to_text(
                    element["normalized_rows"]
                )

                text = (
                    f"Table classification: {classification}\n{text}"
                )

                # Removed redundant table classification prefix

            else:
                continue

            if not text.strip():
                continue

            pages = set(element["source_pages"])

            # Tables are handled independently to avoid
            # merging unrelated table content with paragraphs.
            if element_type == "table":

                if current_text:
                    save_chunk(
                        current_text,
                        current_pages,
                        "paragraph"
                    )
                    current_text = ""
                    current_pages = set()

                for part in self.split_text(
                    text, self.max_tokens
                ):
                    save_chunk(part, pages, "table")

                continue

            # Split an oversized paragraph.
            if self.count_tokens(text) > self.max_tokens:

                if current_text:
                    save_chunk(
                        current_text,
                        current_pages,
                        "paragraph"
                    )
                    current_text = ""
                    current_pages = set()

                parts = self.split_text(
                    text, self.max_tokens
                )

                for part in parts:
                    save_chunk(
                        part,
                        pages,
                        "paragraph"
                    )

                continue

            combined = (
                current_text + "\n\n" + text
                if current_text else text
            )

            if (
                current_text
                and self.count_tokens(combined) > self.target_tokens
            ):
                previous_text = current_text

                save_chunk(
                    previous_text,
                    current_pages,
                    "paragraph"
                )

                # Preserve some overlap for context.
                previous_tokens = self.encoder.encode(
                    previous_text
                )

                overlap = self.encoder.decode(
                    previous_tokens[-self.overlap_tokens:]
                )

                current_text = overlap + "\n\n" + text
                current_pages = pages.copy()

            else:
                current_text = combined
                current_pages.update(pages)

        if current_text:
            save_chunk(
                current_text,
                current_pages,
                "paragraph"
            )

        return chunks
