import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def get_optional_env(name: str) -> str | None:
    value = os.getenv(name)

    if value is None:
        return None

    value = value.strip()
    return value or None


@dataclass(frozen=True)
class Settings:
    base_dir: Path = BASE_DIR

    data_dir: Path = BASE_DIR / "data_source" / "generative_ai"
    chroma_dir: Path = BASE_DIR / "database" / "chroma_db"

    collection_name: str = "vietnamese_docs"

    embedding_model: str = (
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    )

    llm_model: str = "Qwen/Qwen2.5-3B-Instruct"

    chunk_size: int = 400
    chunk_overlap: int = 120
    top_k: int = 4

    temperature: float = 0.2
    max_new_tokens: int = 450

    huggingface_token: str | None = get_optional_env("HF_TOKEN")


settings = Settings()
