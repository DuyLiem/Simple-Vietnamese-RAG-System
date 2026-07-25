from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import settings


class ChromaVectorStore:
    def __init__(self) -> None:
        self.embedding = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )

        self.db: Chroma | None = None

    def create(self, documents: list[Document]) -> Chroma:
        if not documents:
            raise ValueError(
                "Không có document để tạo vector database."
            )

        self.db = Chroma.from_documents(
            documents=documents,
            embedding=self.embedding,
            collection_name=settings.collection_name,
            persist_directory=str(settings.chroma_dir),
        )

        return self.db

    def load(self) -> Chroma:
        if not settings.chroma_dir.exists():
            raise FileNotFoundError(
                "Chưa có ChromaDB. Hãy chạy `python ingest.py` trước."
            )

        self.db = Chroma(
            collection_name=settings.collection_name,
            embedding_function=self.embedding,
            persist_directory=str(settings.chroma_dir),
        )

        return self.db

    def get_retriever(self, top_k: int | None = None):
        if self.db is None:
            self.load()

        return self.db.as_retriever(
            search_type="similarity",
            search_kwargs={"k": top_k or settings.top_k},
        )
