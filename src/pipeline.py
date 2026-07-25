from src.llm.huggingface_llm import create_huggingface_llm
from src.rag.chain import create_rag_chain
from src.vectorstore.chroma_store import ChromaVectorStore


class RAGPipeline:
    def __init__(self) -> None:
        self.vector_store = ChromaVectorStore()
        self.llm = None
        self.rag_chain = None

    def initialize(self) -> None:
        print("Đang tải Vector Database...")
        self.vector_store.load()

        print("Đang tải mô hình ngôn ngữ...")
        self.llm = create_huggingface_llm()

        retriever = self.vector_store.get_retriever()

        self.rag_chain = create_rag_chain(
            llm=self.llm,
            retriever=retriever,
        )

        print("Khởi tạo hệ thống RAG thành công.")

    def answer_question(self, question: str) -> str:
        question = question.strip()

        if not question:
            return "Bạn chưa nhập câu hỏi."

        if self.rag_chain is None:
            return "Hệ thống RAG chưa được khởi tạo."

        try:
            return self.rag_chain.invoke(question)
        except Exception as error:
            return f"Đã xảy ra lỗi: {error}"
