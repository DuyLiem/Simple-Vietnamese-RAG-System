from collections.abc import Callable
from time import perf_counter
from typing import TypeVar

from src.llm.huggingface_llm import create_huggingface_llm
from src.rag.chain import create_rag_chain, format_documents
from src.rag.parser import FocusedAnswerParser
from src.rag.prompts import RAG_PROMPT
from src.vectorstore.chroma_store import ChromaVectorStore


T = TypeVar("T")


class RAGPipeline:
    def __init__(self) -> None:
        self.vector_store = ChromaVectorStore()
        self.llm = None
        self.rag_chain = None
        self.retriever = None
        self.answer_parser = FocusedAnswerParser()

    def _run_with_timing(self, step_name: str, step: Callable[[], T]) -> T:
        print(f"[LOG] ĐANG CHẠY: {step_name}", flush=True)
        start_time = perf_counter()

        try:
            return step()
        finally:
            elapsed_seconds = perf_counter() - start_time
            print(
                f"[LOG] XONG: {step_name} | "
                f"Thời gian: {elapsed_seconds:.3f} giây",
                flush=True,
            )

    def initialize(self) -> None:
        print("Đang tải Vector Database...")
        self._run_with_timing(
            "Tải Vector Database",
            self.vector_store.load,
        )

        print("Đang tải mô hình ngôn ngữ...")
        self.llm = self._run_with_timing(
            "Tải mô hình ngôn ngữ",
            create_huggingface_llm,
        )

        self.retriever = self.vector_store.get_retriever()

        self.rag_chain = create_rag_chain(
            llm=self.llm,
            retriever=self.retriever,
        )

        print("Khởi tạo hệ thống RAG thành công.")

    def answer_question(self, question: str) -> str:
        question = question.strip()

        if not question:
            return "Bạn chưa nhập câu hỏi."

        if self.rag_chain is None:
            return "Hệ thống RAG chưa được khởi tạo."

        if self.retriever is None or self.llm is None:
            return "Hệ thống RAG chưa được khởi tạo đầy đủ."

        request_start_time = perf_counter()
        print("=" * 70, flush=True)
        print(
            f"[LOG] NHẬN CÂU HỎI: {len(question)} ký tự",
            flush=True,
        )

        try:
            documents = self._run_with_timing(
                "Truy xuất tài liệu liên quan từ Vector Database",
                lambda: self.retriever.invoke(question),
            )
            print(
                f"[LOG] KẾT QUẢ: Lấy được {len(documents)} tài liệu",
                flush=True,
            )

            context = self._run_with_timing(
                "Ghép nội dung tài liệu thành context",
                lambda: format_documents(documents),
            )
            print(
                f"[LOG] KẾT QUẢ: Context dài {len(context)} ký tự",
                flush=True,
            )

            prompt = self._run_with_timing(
                "Tạo prompt gửi vào mô hình",
                lambda: RAG_PROMPT.invoke(
                    {
                        "context": context,
                        "question": question,
                    }
                ),
            )

            raw_answer = self._run_with_timing(
                "Mô hình LLM sinh câu trả lời",
                lambda: self.llm.invoke(prompt),
            )

            answer = self._run_with_timing(
                "Làm sạch và parse câu trả lời",
                lambda: self.answer_parser.invoke(raw_answer),
            )
            print(
                f"[LOG] KẾT QUẢ: Câu trả lời dài {len(answer)} ký tự",
                flush=True,
            )

            return answer
        except Exception as error:
            print(f"[LOG] LỖI: {error}", flush=True)
            return f"Đã xảy ra lỗi: {error}"
        finally:
            total_elapsed_seconds = perf_counter() - request_start_time
            print(
                f"[LOG] TỔNG THỜI GIAN TRẢ LỜI: "
                f"{total_elapsed_seconds:.3f} giây",
                flush=True,
            )
            print("=" * 70, flush=True)
