
import tiktoken
from pathlib import Path
import sys
import re
from app.core.observability import observe_if_configured, update_current_span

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

    def split_semantic_blocks(self, text):
        """
        Split paragraph text into semantic blocks before token splitting.

        Boundaries are based on common policy-document structures:
        - numbered headings (e.g. 6.1, 6.1.1)
        - bullet markers (e.g. • item)
        """

        text = re.sub(r"\s+", " ", text).strip()

        if not text:
            return []

        boundary_pattern = re.compile(
            r"(?=(?:\b\d+(?:\.\d+){1,3}\.?(?:\s+|$)|\s[•\-]\s+))"
        )

        starts = [0]

        for match in boundary_pattern.finditer(text):
            index = match.start()

            if index > 0:
                starts.append(index)

        starts = sorted(set(starts))
        starts.append(len(text))

        blocks = []

        for i in range(len(starts) - 1):
            block = text[starts[i]:starts[i + 1]].strip()

            if block:
                blocks.append(block)

        return blocks

    def extract_section_hint(self, text):
        """Best-effort section hint for retrieval metadata."""

        text = text.strip()

        numbered_heading = re.match(
            r"^(\d+(?:\.\d+){0,3})\.?\s+([^\n•]+)",
            text
        )

        if numbered_heading:
            number = numbered_heading.group(1).strip()
            title = numbered_heading.group(2).strip()
            return f"{number} {title}".strip()

        bullet_heading = re.match(r"^[•\-]\s+([^\n]+)", text)

        if bullet_heading:
            return bullet_heading.group(1).strip()[:80]

        first_sentence = re.split(r"[\.!?]", text, maxsplit=1)[0].strip()

        if first_sentence:
            return first_sentence[:80]

        return None

    @observe_if_configured(name="create_chunks", as_type="chain", capture_input=False, capture_output=False)
    def create_chunks(self, document):

        update_current_span(
            input={
                "element_count": len(document["content"]),
                "max_tokens": self.max_tokens,
                "target_tokens": self.target_tokens,
            }
        )

        chunks = []
        current_text = ""
        current_pages = set()
        current_source_ids = []
        current_section_hint = None
        chunk_number = 1

        def save_chunk(
            text,
            pages,
            element_type,
            source_element_ids,
            section_hint=None,
            table_classification=None
        ):
            nonlocal chunk_number

            if not text.strip():
                return

            sorted_pages = sorted(pages)

            chunks.append({
                "chunk_id": (
                    f"{document['document_id']}-chunk-{chunk_number}"
                ),
                "chunk_index": chunk_number,
                "document_id": document["document_id"],
                "document_name": document["document_name"],
                "document_family_id": document.get("document_family_id", document["document_name"]),
                "document_version": document.get("document_version", "1"),
                "file_hash": document.get("file_hash"),
                "approval_status": document.get("approval_status", "approved"),
                "lifecycle_status": document.get("lifecycle_status", "active"),
                "effective_from": document.get("effective_from"),
                "effective_to": document.get("effective_to"),
                "supersedes_document_id": document.get("supersedes_document_id"),
                "content": text.strip(),
                "content_type": element_type,
                "source_pages": sorted_pages,
                "page_start": sorted_pages[0],
                "page_end": sorted_pages[-1],
                "section_hint": section_hint,
                "table_classification": table_classification,
                "source_element_id": source_element_ids,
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
            element_id = element.get("element_id")
            element_section_hint = None

            if element_type == "paragraph":
                semantic_blocks = self.split_semantic_blocks(text)

                if not semantic_blocks:
                    semantic_blocks = [text]

                for block in semantic_blocks:

                    block_section_hint = self.extract_section_hint(block)

                    # Split an oversized semantic block.
                    if self.count_tokens(block) > self.max_tokens:

                        if current_text:
                            save_chunk(
                                current_text,
                                current_pages,
                                "paragraph",
                                current_source_ids,
                                current_section_hint,
                            )
                            current_text = ""
                            current_pages = set()
                            current_source_ids = []
                            current_section_hint = None

                        parts = self.split_text(
                            block, self.max_tokens
                        )

                        for part in parts:
                            save_chunk(
                                part,
                                pages,
                                "paragraph",
                                [element_id] if element_id else [],
                                block_section_hint,
                            )

                        continue

                    combined = (
                        current_text + "\n\n" + block
                        if current_text else block
                    )

                    if (
                        current_text
                        and self.count_tokens(combined) > self.target_tokens
                    ):
                        previous_text = current_text

                        save_chunk(
                            previous_text,
                            current_pages,
                            "paragraph",
                            current_source_ids,
                            current_section_hint,
                        )

                        # Preserve some overlap for context.
                        previous_tokens = self.encoder.encode(
                            previous_text
                        )

                        overlap = self.encoder.decode(
                            previous_tokens[-self.overlap_tokens:]
                        )

                        current_text = overlap + "\n\n" + block
                        current_pages = pages.copy()
                        current_source_ids = (
                            [element_id] if element_id else []
                        )
                        current_section_hint = block_section_hint

                    else:
                        current_text = combined
                        current_pages.update(pages)
                        if element_id and element_id not in current_source_ids:
                            current_source_ids.append(element_id)
                        if not current_section_hint and block_section_hint:
                            current_section_hint = block_section_hint

                continue

            # Tables are handled independently to avoid
            # merging unrelated table content with paragraphs.
            if element_type == "table":

                if current_text:
                    save_chunk(
                        current_text,
                        current_pages,
                        "paragraph",
                        current_source_ids,
                        current_section_hint,
                    )
                    current_text = ""
                    current_pages = set()
                    current_source_ids = []
                    current_section_hint = None

                for part in self.split_text(
                    text, self.max_tokens
                ):
                    save_chunk(
                        part,
                        pages,
                        "table",
                        [element_id] if element_id else [],
                        section_hint=None,
                        table_classification=classification,
                    )

                continue

        if current_text:
            save_chunk(
                current_text,
                current_pages,
                "paragraph",
                current_source_ids,
                current_section_hint,
            )

        chunk_type_counts = {}
        for chunk in chunks:
            content_type = chunk["content_type"]
            chunk_type_counts[content_type] = chunk_type_counts.get(content_type, 0) + 1

        update_current_span(
            output={"chunk_count": len(chunks)},
            metadata={"chunk_counts_by_type": chunk_type_counts},
        )
        return chunks
