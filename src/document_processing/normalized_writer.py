import json
import re
from pathlib import Path

from src.document_processing.metadata import NormalizedDocument


class NormalizedDocumentWriter:
    def __init__(self, output_dir: str | Path = "database/normalized") -> None:
        self.output_dir = Path(output_dir)
        self.markdown_dir = self.output_dir / "markdown"
        self.jsonl_dir = self.output_dir / "jsonl"
        self.metadata_dir = self.output_dir / "metadata"

    def save(self, documents: list[NormalizedDocument]) -> list[Path]:
        self._ensure_dirs()

        saved_paths: list[Path] = []

        markdown_documents = [
            document
            for document in documents
            if document.metadata.get("normalized_format") == "markdown"
        ]
        jsonl_documents = [
            document
            for document in documents
            if document.metadata.get("normalized_format") == "jsonl"
        ]

        saved_paths.extend(self._save_markdown_documents(markdown_documents))
        saved_paths.extend(self._save_jsonl_documents(jsonl_documents))

        return saved_paths

    def _save_markdown_documents(
        self,
        documents: list[NormalizedDocument],
    ) -> list[Path]:
        saved_paths: list[Path] = []

        for document in documents:
            source_name = document.metadata.get("source_file", "document")
            output_key = self._safe_stem(source_name)

            markdown_path = self.markdown_dir / f"{output_key}.md"
            metadata_path = self.metadata_dir / f"{output_key}.metadata.json"

            markdown_path.write_text(document.content, encoding="utf-8")
            self._write_json(metadata_path, document.metadata)

            saved_paths.extend([markdown_path, metadata_path])

        return saved_paths

    def _save_jsonl_documents(
        self,
        documents: list[NormalizedDocument],
    ) -> list[Path]:
        saved_paths: list[Path] = []
        documents_by_output: dict[str, list[NormalizedDocument]] = {}

        for document in documents:
            source_name = document.metadata.get("source_file", "table")
            sheet_name = document.metadata.get("sheet_name")
            output_key = self._safe_stem(source_name)

            if sheet_name:
                output_key = f"{output_key}__{self._safe_stem(sheet_name)}"

            documents_by_output.setdefault(output_key, []).append(document)

        for output_key, grouped_documents in documents_by_output.items():
            jsonl_path = self.jsonl_dir / f"{output_key}.jsonl"
            metadata_path = self.metadata_dir / f"{output_key}.metadata.json"

            jsonl_content = "\n".join(
                document.content for document in grouped_documents
            )
            jsonl_path.write_text(jsonl_content, encoding="utf-8")

            self._write_json(
                metadata_path,
                self._build_jsonl_metadata(grouped_documents),
            )

            saved_paths.extend([jsonl_path, metadata_path])

        return saved_paths

    def _build_jsonl_metadata(
        self,
        documents: list[NormalizedDocument],
    ) -> dict:
        first_metadata = documents[0].metadata

        return {
            "source_file": first_metadata.get("source_file"),
            "source_path": first_metadata.get("source_path"),
            "source_type": first_metadata.get("source_type"),
            "sheet_name": first_metadata.get("sheet_name"),
            "row_count": len(documents),
            "content_type": first_metadata.get("content_type"),
            "extraction_method": first_metadata.get("extraction_method"),
            "normalized_format": "jsonl",
        }

    def _ensure_dirs(self) -> None:
        self.markdown_dir.mkdir(parents=True, exist_ok=True)
        self.jsonl_dir.mkdir(parents=True, exist_ok=True)
        self.metadata_dir.mkdir(parents=True, exist_ok=True)

    def _safe_stem(self, value: str) -> str:
        stem = Path(value).stem
        stem = re.sub(r"[^a-zA-Z0-9._-]+", "_", stem)
        return stem.strip("_") or "document"

    def _write_json(self, path: Path, data: dict) -> None:
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )