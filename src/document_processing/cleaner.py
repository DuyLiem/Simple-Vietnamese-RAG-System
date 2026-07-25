import re
import unicodedata


def clean_vietnamese_text(text: str) -> str:
    if not text:
        return ""

    # Chuẩn hóa Unicode tiếng Việt.
    text = unicodedata.normalize("NFC", text)

    # Loại bỏ ký tự điều khiển nhưng giữ xuống dòng và tab.
    text = "".join(
        character
        for character in text
        if not unicodedata.category(character).startswith("C")
        or character in "\n\t"
    )

    # Gộp khoảng trắng.
    text = re.sub(r"[ \t]+", " ", text)

    # Không để quá nhiều dòng trống liên tiếp.
    text = re.sub(r"\n\s*\n+", "\n\n", text)

    return text.strip()
