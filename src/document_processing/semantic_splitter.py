import math
import re
from dataclasses import dataclass
from statistics import quantiles

from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import settings
from src.document_processing.metadata import NormalizedDocument, merge_metadata


PAGE_MARKER_PATTERN = re.compile(
    r"<!--\s*source:\s*(?P<source>.*?),\s*page:\s*(?P<page>\d+)\s*-->",
    re.IGNORECASE,
)
SECTION_PATTERN = re.compile(
    r"(?m)^(?=(?:CHƯƠNG|Chương|ĐIỀU|Điều)\s+[^\n]+)",
)


@dataclass
class TextUnit:
    content: str
    page_start: int
    page_end: int


class SemanticMarkdownSplitter:
    def __init__(
        self,
        max_chunk_size: int = 1600,
        min_chunk_size: int = 300,
        breakpoint_percentile: int = 85,
        embedding_model: str | None = None,
    ) -> None:
        self._validate_options(
            max_chunk_size=max_chunk_size,
            min_chunk_size=min_chunk_size,
            breakpoint_percentile=breakpoint_percentile,
        )
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.breakpoint_percentile = breakpoint_percentile
        self.embedding = HuggingFaceEmbeddings(
            model_name=embedding_model or settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

    def split(self, document: NormalizedDocument) -> list[Document]:
        units = self._create_text_units(document.content)

        if not units:
            return []

        if len(units) == 1:
            chunk_units = units
            threshold = None
            breakpoint_count = 0
        else:
            embeddings = self.embedding.embed_documents(
                [unit.content for unit in units]
            )
            similarities = self._adjacent_cosine_similarities(embeddings)
            distances = [1 - similarity for similarity in similarities]
            threshold = self._distance_threshold(distances)
            breakpoints = self._find_breakpoints(distances, threshold)
            chunk_units = self._pack_units_with_breakpoints(units, breakpoints)
            breakpoint_count = len(breakpoints)

        return self._to_documents(
            chunk_units=chunk_units,
            source_document=document,
            threshold=threshold,
            breakpoint_count=breakpoint_count,
        )

    def _create_text_units(self, content: str) -> list[TextUnit]:
        if not content.strip():
            return []

        page_units = self._split_by_page_markers(content)
        return self._split_units_by_sections(page_units)

    def _split_by_page_markers(self, content: str) -> list[TextUnit]:
        matches = list(PAGE_MARKER_PATTERN.finditer(content))

        if not matches:
            return [TextUnit(content=content.strip(), page_start=1, page_end=1)]

        units: list[TextUnit] = []

        for index, match in enumerate(matches):
            page_number = int(match.group("page"))
            page_start = match.end()
            page_end = matches[index + 1].start() if index + 1 < len(matches) else len(content)
            page_content = self._clean_page_content(content[page_start:page_end])

            if page_content:
                units.append(
                    TextUnit(
                        content=page_content,
                        page_start=page_number,
                        page_end=page_number,
                    )
                )

        return units

    def _split_units_by_sections(self, units: list[TextUnit]) -> list[TextUnit]:
        section_units: list[TextUnit] = []

        for unit in units:
            parts = [part.strip() for part in SECTION_PATTERN.split(unit.content)]
            parts = [part for part in parts if part]

            for part in parts:
                if len(part) <= self.max_chunk_size:
                    section_units.append(
                        TextUnit(
                            content=part,
                            page_start=unit.page_start,
                            page_end=unit.page_end,
                        )
                    )
                else:
                    section_units.extend(self._split_long_text_unit(unit, part))

        return section_units

    def _split_long_text_unit(self, unit: TextUnit, text: str) -> list[TextUnit]:
        paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text)]
        paragraphs = [part for part in paragraphs if part]
        split_units: list[TextUnit] = []
        current_parts: list[str] = []
        current_size = 0

        for paragraph in paragraphs:
            paragraph_size = len(paragraph)

            if paragraph_size > self.max_chunk_size:
                if current_parts:
                    split_units.append(
                        TextUnit(
                            content="\n\n".join(current_parts),
                            page_start=unit.page_start,
                            page_end=unit.page_end,
                        )
                    )
                    current_parts = []
                    current_size = 0

                split_units.extend(self._split_oversized_paragraph(unit, paragraph))
                continue

            next_size = current_size + paragraph_size + (2 if current_parts else 0)

            if current_parts and next_size > self.max_chunk_size:
                split_units.append(
                    TextUnit(
                        content="\n\n".join(current_parts),
                        page_start=unit.page_start,
                        page_end=unit.page_end,
                    )
                )
                current_parts = [paragraph]
                current_size = paragraph_size
            else:
                current_parts.append(paragraph)
                current_size = next_size

        if current_parts:
            split_units.append(
                TextUnit(
                    content="\n\n".join(current_parts),
                    page_start=unit.page_start,
                    page_end=unit.page_end,
                )
            )

        return split_units

    def _split_oversized_paragraph(self, unit: TextUnit, text: str) -> list[TextUnit]:
        sentences = re.split(r"(?<=[.!?。])\s+", text)
        chunks: list[TextUnit] = []
        current = ""

        for sentence in sentences:
            sentence = sentence.strip()

            if not sentence:
                continue

            if current and len(current) + len(sentence) + 1 > self.max_chunk_size:
                chunks.append(
                    TextUnit(
                        content=current.strip(),
                        page_start=unit.page_start,
                        page_end=unit.page_end,
                    )
                )
                current = sentence
            else:
                current = f"{current} {sentence}".strip()

        if current:
            chunks.append(
                TextUnit(
                    content=current.strip(),
                    page_start=unit.page_start,
                    page_end=unit.page_end,
                )
            )

        return chunks

    def _adjacent_cosine_similarities(
        self,
        embeddings: list[list[float]],
    ) -> list[float]:
        return [
            self._cosine_similarity(embeddings[index], embeddings[index + 1])
            for index in range(len(embeddings) - 1)
        ]

    def _cosine_similarity(self, left: list[float], right: list[float]) -> float:
        dot_product = sum(
            left_value * right_value
            for left_value, right_value in zip(left, right)
        )
        left_norm = math.sqrt(sum(value * value for value in left))
        right_norm = math.sqrt(sum(value * value for value in right))

        if left_norm == 0 or right_norm == 0:
            return 0.0

        return dot_product / (left_norm * right_norm)

    def _distance_threshold(self, distances: list[float]) -> float:
        if len(distances) < 2:
            return distances[0] if distances else 1.0

        percentile_index = max(0, min(98, self.breakpoint_percentile - 1))
        return quantiles(distances, n=100, method="inclusive")[percentile_index]

    def _find_breakpoints(
        self,
        distances: list[float],
        threshold: float,
    ) -> set[int]:
        return {
            index
            for index, distance in enumerate(distances)
            if distance >= threshold
        }

    def _pack_units_with_breakpoints(
        self,
        units: list[TextUnit],
        breakpoints: set[int],
    ) -> list[TextUnit]:
        chunks: list[TextUnit] = []
        current_parts: list[str] = []
        current_page_start: int | None = None
        current_page_end: int | None = None
        current_size = 0

        for index, unit in enumerate(units):
            unit_size = len(unit.content)
            next_size = current_size + unit_size + (2 if current_parts else 0)
            size_break = current_parts and next_size > self.max_chunk_size
            semantic_break = (
                current_parts
                and current_size >= self.min_chunk_size
                and index - 1 in breakpoints
            )

            if size_break or semantic_break:
                chunks.append(
                    TextUnit(
                        content="\n\n".join(current_parts),
                        page_start=current_page_start or unit.page_start,
                        page_end=current_page_end or unit.page_end,
                    )
                )
                current_parts = []
                current_page_start = None
                current_page_end = None
                current_size = 0

            current_parts.append(unit.content)
            current_page_start = unit.page_start if current_page_start is None else min(current_page_start, unit.page_start)
            current_page_end = unit.page_end if current_page_end is None else max(current_page_end, unit.page_end)
            current_size = current_size + unit_size + (2 if len(current_parts) > 1 else 0)

        if current_parts:
            chunks.append(
                TextUnit(
                    content="\n\n".join(current_parts),
                    page_start=current_page_start or 1,
                    page_end=current_page_end or current_page_start or 1,
                )
            )

        return chunks

    def _to_documents(
        self,
        chunk_units: list[TextUnit],
        source_document: NormalizedDocument,
        threshold: float | None,
        breakpoint_count: int,
    ) -> list[Document]:
        documents: list[Document] = []
        source_key = self._source_key(source_document.metadata)

        for chunk_index, unit in enumerate(chunk_units):
            metadata = merge_metadata(
                source_document.metadata,
                {
                    "page_start": unit.page_start,
                    "page_end": unit.page_end,
                    "content_type": "chunk",
                    "chunk_id": f"{source_key}__chunk_{chunk_index:04d}",
                    "chunk_index": chunk_index,
                    "chunking_strategy": "embedding_semantic_cosine",
                    "char_count": len(unit.content),
                    "semantic_breakpoint_percentile": self.breakpoint_percentile,
                    "semantic_distance_threshold": threshold,
                    "semantic_breakpoint_count": breakpoint_count,
                },
            )

            documents.append(
                Document(
                    page_content=unit.content,
                    metadata=metadata,
                )
            )

        return documents

    def _clean_page_content(self, content: str) -> str:
        content = content.replace("\r\n", "\n")
        content = re.sub(r"^\s*---\s*", "", content.strip())
        content = re.sub(r"\s*---\s*$", "", content.strip())
        return content.strip()

    def _source_key(self, metadata: dict) -> str:
        source_file = metadata.get("source_file", "document")
        stem = re.sub(r"[^a-zA-Z0-9._-]+", "_", source_file.rsplit(".", 1)[0])
        return stem.strip("_") or "document"

    def _validate_options(
        self,
        max_chunk_size: int,
        min_chunk_size: int,
        breakpoint_percentile: int,
    ) -> None:
        if max_chunk_size <= 0:
            raise ValueError("max_chunk_size phai lon hon 0.")

        if min_chunk_size < 0:
            raise ValueError("min_chunk_size khong duoc am.")

        if min_chunk_size >= max_chunk_size:
            raise ValueError("min_chunk_size phai nho hon max_chunk_size.")

        if not 0 < breakpoint_percentile < 100:
            raise ValueError("breakpoint_percentile phai nam trong khoang 1..99.")