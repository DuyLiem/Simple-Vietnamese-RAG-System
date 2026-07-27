from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader

from src.document_processing.cleaner import clean_vietnamese_text
from src.document_processing.metadata import (
    NormalizedDocument,
    build_file_metadata,
    merge_metadata,
)

import json
import pandas as pd

class MarkdownNormalizer:
    def normalize_pdf(self, pdf_path: str | Path) -> list[NormalizedDocument]:
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"Khong tim thay file: {pdf_path}")

        file_metadata = build_file_metadata(pdf_path)
        loader = PyPDFLoader(str(pdf_path))
        pages = loader.load()

        markdown_pages: list[str] = []

        for page in pages:
            cleaned_content = clean_vietnamese_text(page.page_content)

            if not cleaned_content:
                continue

            page_number = page.metadata.get("page", 0) + 1

            markdown_pages.append(
                self._page_to_markdown(
                    content=cleaned_content,
                    page_number=page_number,
                    source_file=pdf_path.name,
                )
            )

        if not markdown_pages:
            return []

        document_metadata = {
            "source_type": "pdf",
            "page_start": 1,
            "page_end": len(pages),
            "content_type": "document",
            "extraction_method": "pdf_text",
            "normalized_format": "markdown",
        }

        full_markdown = "\n\n---\n\n".join(markdown_pages)

        return [
            NormalizedDocument(
                content=full_markdown,
                metadata=merge_metadata(file_metadata, document_metadata),
            )
        ]

    def _page_to_markdown(
        self,
        content: str,
        page_number: int,
        source_file: str,
    ) -> str:
        return (
            f"<!-- source: {source_file}, page: {page_number} -->\n\n"
            f"{content}"
        )


class TableNormalizer:
    def normalize_excel(self, excel_path: str | Path) -> list[NormalizedDocument]:
        excel_path = Path(excel_path)

        if not excel_path.exists():
            raise FileNotFoundError(f"Khong tim thay file: {excel_path}")

        file_metadata = build_file_metadata(excel_path)
        sheets = pd.read_excel(excel_path, sheet_name=None)

        normalized_documents: list[NormalizedDocument] = []

        for sheet_name, dataframe in sheets.items():
            dataframe = dataframe.fillna("")

            for row_index, row in dataframe.iterrows():
                columns = row.to_dict()

                content = json.dumps(
                    {
                        "sheet": sheet_name,
                        "row": row_index + 2,
                        "columns": columns,
                    },
                    ensure_ascii=False,
                )

                row_metadata = {
                    "source_type": "excel",
                    "sheet_name": sheet_name,
                    "row_index": row_index + 2,
                    "content_type": "table_row",
                    "extraction_method": "excel_parse",
                    "normalized_format": "jsonl",
                }

                normalized_documents.append(
                    NormalizedDocument(
                        content=content,
                        metadata=merge_metadata(file_metadata, row_metadata),
                    )
                )

        return normalized_documents


    def normalize_csv(self, csv_path: str | Path) -> list[NormalizedDocument]:
        csv_path = Path(csv_path)

        if not csv_path.exists():
            raise FileNotFoundError(f"Khong tim thay file: {csv_path}")

        file_metadata = build_file_metadata(csv_path)
        dataframe = pd.read_csv(csv_path).fillna("")

        normalized_documents: list[NormalizedDocument] = []

        for row_index, row in dataframe.iterrows():
            columns = row.to_dict()

            content = json.dumps(
                {
                    "row": row_index + 2,
                    "columns": columns,
                },
                ensure_ascii=False,
            )

            row_metadata = {
                "source_type": "csv",
                "row_index": row_index + 2,
                "content_type": "table_row",
                "extraction_method": "csv_parse",
                "normalized_format": "jsonl",
            }

            normalized_documents.append(
                NormalizedDocument(
                    content=content,
                    metadata=merge_metadata(file_metadata, row_metadata),
                )
            )

        return normalized_documents   