from src.config import settings
from src.document_processing.loader import PDFLoader
from src.document_processing.splitter import DocumentSplitter
from src.vectorstore.chroma_store import ChromaVectorStore


def main() -> None:
    loader = PDFLoader()
    splitter = DocumentSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    )

    documents = loader.load_directory(settings.data_dir)
    chunks = splitter.split(documents)

    vector_store = ChromaVectorStore()
    vector_store.create(chunks)

    print(f"Đã xử lý {len(documents)} trang.")
    print(f"Đã tạo {len(chunks)} chunks.")
    print("Đã tạo xong vector database.")


if __name__ == "__main__":
    main()
