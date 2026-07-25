from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class DocumentSplitter:
    def __init__(
        self,
        chunk_size: int = 400,
        chunk_overlap: int = 120,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size phải lớn hơn 0.")

        if chunk_overlap < 0:
            raise ValueError("chunk_overlap không được âm.")

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap phải nhỏ hơn chunk_size."
            )

        self.splitter = RecursiveCharacterTextSplitter(
            separators=["\n\n", "\n", ". ", "; ", ", ", " ", ""],
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
        )

    def split(
        self,
        documents: list[Document],
    ) -> list[Document]:
        if not documents:
            raise ValueError("Danh sách documents đang rỗng.")

        chunks = self.splitter.split_documents(documents)

        for index, chunk in enumerate(chunks):
            chunk.metadata["chunk_id"] = index

        return chunks
