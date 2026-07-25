from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from tqdm import tqdm

from src.document_processing.cleaner import clean_vietnamese_text


class PDFLoader:
    def load_file(self, pdf_path: str | Path) -> list[Document]:
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"Không tìm thấy file: {pdf_path}")

        loader = PyPDFLoader(str(pdf_path))
        documents = loader.load()

        cleaned_documents: list[Document] = []

        for document in documents:
            cleaned_content = clean_vietnamese_text(document.page_content)

            if not cleaned_content:
                continue

            document.page_content = cleaned_content
            document.metadata["file_name"] = pdf_path.name
            document.metadata["source"] = str(pdf_path)

            cleaned_documents.append(document)

        return cleaned_documents

    def load_directory(self, directory: str | Path) -> list[Document]:
        directory = Path(directory)
        pdf_files = list(directory.glob("*.pdf"))

        if not pdf_files:
            raise ValueError(
                f"Không tìm thấy file PDF trong thư mục: {directory}"
            )

        documents: list[Document] = []

        for pdf_file in tqdm(pdf_files, desc="Đang đọc PDF"):
            try:
                file_documents = self.load_file(pdf_file)
                documents.extend(file_documents)
            except Exception as error:
                print(f"Không thể đọc {pdf_file.name}: {error}")

        if not documents:
            raise ValueError("Không đọc được nội dung từ các file PDF.")

        return documents
