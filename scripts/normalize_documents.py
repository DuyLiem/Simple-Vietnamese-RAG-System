from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.document_processing.normalized_writer import NormalizedDocumentWriter
from src.document_processing.normalizer import MarkdownNormalizer, TableNormalizer


INPUT_DIR = Path("data_source/ĐHBKHN")
OUTPUT_DIR = Path("database/normalized")
SUPPORTED_EXTENSIONS = {".pdf", ".xlsx", ".csv"}


def normalize_file(file_path: Path):
    extension = file_path.suffix.lower()

    if extension == ".pdf":
        return MarkdownNormalizer().normalize_pdf(file_path)

    if extension == ".xlsx":
        return TableNormalizer().normalize_excel(file_path)

    if extension == ".csv":
        return TableNormalizer().normalize_csv(file_path)

    return []


def iter_supported_files(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"Khong tim thay thu muc input: {input_dir}")

    return sorted(
        file_path
        for file_path in input_dir.rglob("*")
        if file_path.is_file()
        and file_path.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def main() -> None:
    files = iter_supported_files(INPUT_DIR)

    if not files:
        print(f"Khong tim thay file ho tro trong: {INPUT_DIR}")
        return

    writer = NormalizedDocumentWriter(OUTPUT_DIR)
    total_documents = 0
    total_saved_files = 0

    print(f"Input dir: {INPUT_DIR}")
    print(f"Output dir: {OUTPUT_DIR}")
    print(f"So file can normalize: {len(files)}")

    for file_path in files:
        print(f"\nDang normalize: {file_path}")

        try:
            documents = normalize_file(file_path)
        except Exception as error:
            print(f"- Loi: {error}")
            continue

        saved_paths = writer.save(documents)
        total_documents += len(documents)
        total_saved_files += len(saved_paths)

        print(f"- So NormalizedDocument: {len(documents)}")
        print(f"- So file da luu: {len(saved_paths)}")

        for saved_path in saved_paths:
            print(f"  + {saved_path}")

    print("\nHoan thanh normalize.")
    print(f"Tong NormalizedDocument: {total_documents}")
    print(f"Tong file da luu: {total_saved_files}")


if __name__ == "__main__":
    main()