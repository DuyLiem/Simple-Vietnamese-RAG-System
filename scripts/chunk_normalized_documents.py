import json
import re
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.document_processing.metadata import NormalizedDocument
from src.document_processing.semantic_splitter import SemanticMarkdownSplitter


NORMALIZED_DIR = Path("database/normalized")
MARKDOWN_DIR = NORMALIZED_DIR / "markdown"
METADATA_DIR = NORMALIZED_DIR / "metadata"
CHUNKS_DIR = Path("database/chunks")


def safe_stem(value: str) -> str:
    stem = Path(value).stem
    stem = re.sub(r"[^a-zA-Z0-9._-]+", "_", stem)
    return stem.strip("_") or "document"


def load_normalized_markdown(markdown_path: Path) -> NormalizedDocument:
    metadata_path = METADATA_DIR / f"{markdown_path.stem}.metadata.json"

    if not metadata_path.exists():
        raise FileNotFoundError(f"Khong tim thay metadata: {metadata_path}")

    content = markdown_path.read_text(encoding="utf-8")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    return NormalizedDocument(content=content, metadata=metadata)


def save_chunks(source_name: str, chunks) -> Path:
    CHUNKS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = CHUNKS_DIR / f"{safe_stem(source_name)}.chunks.jsonl"

    lines = []

    for chunk in chunks:
        lines.append(
            json.dumps(
                {
                    "page_content": chunk.page_content,
                    "metadata": chunk.metadata,
                },
                ensure_ascii=False,
            )
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def main() -> None:
    if not MARKDOWN_DIR.exists():
        print(f"Khong tim thay thu muc markdown: {MARKDOWN_DIR}")
        return

    markdown_files = sorted(MARKDOWN_DIR.glob("*.md"))

    if not markdown_files:
        print(f"Khong tim thay file Markdown trong: {MARKDOWN_DIR}")
        return

    splitter = SemanticMarkdownSplitter()
    total_chunks = 0

    print(f"Markdown dir: {MARKDOWN_DIR}")
    print(f"Chunks dir: {CHUNKS_DIR}")
    print(f"So file Markdown can chunk: {len(markdown_files)}")

    for markdown_path in markdown_files:
        print(f"\nDang chunk: {markdown_path}")

        try:
            document = load_normalized_markdown(markdown_path)
            chunks = splitter.split(document)
            output_path = save_chunks(markdown_path.stem, chunks)
        except Exception as error:
            print(f"- Loi: {error}")
            continue

        total_chunks += len(chunks)
        print(f"- So chunks: {len(chunks)}")
        print(f"- Saved: {output_path}")

        if chunks:
            first_chunk = chunks[0]
            print("- Chunk dau tien:")
            print(f"  + page_start: {first_chunk.metadata.get('page_start')}")
            print(f"  + page_end: {first_chunk.metadata.get('page_end')}")
            print(f"  + char_count: {first_chunk.metadata.get('char_count')}")
            print(f"  + chunk_id: {first_chunk.metadata.get('chunk_id')}")

    print("\nHoan thanh chunking.")
    print(f"Tong chunks: {total_chunks}")


if __name__ == "__main__":
    main()