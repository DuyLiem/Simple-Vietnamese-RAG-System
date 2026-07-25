import re

from langchain_core.output_parsers import StrOutputParser


class FocusedAnswerParser(StrOutputParser):
    def parse(self, text: str) -> str:
        if not text:
            return "Không nhận được câu trả lời từ mô hình."

        answer = text.strip()

        if "[TRẢ LỜI]:" in answer:
            answer = answer.split("[TRẢ LỜI]:")[-1].strip()

        if "TRẢ LỜI:" in answer:
            answer = answer.split("TRẢ LỜI:")[-1].strip()

        # Xóa tiêu đề Markdown dư thừa.
        answer = re.sub(
            r"^\s*[#>*\-]+\s*",
            "",
            answer,
            flags=re.MULTILINE,
        )

        # Gộp khoảng trắng nhưng vẫn giữ đoạn văn.
        answer = re.sub(r"[ \t]+", " ", answer)
        answer = re.sub(r"\n{3,}", "\n\n", answer)

        return answer.strip()
