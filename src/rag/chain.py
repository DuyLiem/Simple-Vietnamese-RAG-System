from langchain_core.documents import Document
from langchain_core.runnables import RunnablePassthrough

from src.rag.parser import FocusedAnswerParser
from src.rag.prompts import RAG_PROMPT


def format_documents(documents: list[Document]) -> str:
    formatted_documents: list[str] = []
    seen_contents: set[str] = set()

    for document in documents:
        content = document.page_content.strip()

        if not content or content in seen_contents:
            continue

        source = document.metadata.get("file_name", "Không rõ")
        page = document.metadata.get("page", "Không rõ")

        formatted_documents.append(
            f"Nguồn: {source}, trang: {page}\n{content}"
        )

        seen_contents.add(content)

    return "\n\n---\n\n".join(formatted_documents)


def create_rag_chain(llm, retriever):
    return (
        {
            "context": retriever | format_documents,
            "question": RunnablePassthrough(),
        }
        | RAG_PROMPT
        | llm
        | FocusedAnswerParser()
    )
