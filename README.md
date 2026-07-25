# Simple Vietnamese RAG System

Ứng dụng hỏi đáp tài liệu tiếng Việt dùng LangChain, ChromaDB, Hugging Face embeddings và mô hình sinh văn bản Qwen. Pipeline chính gồm tải PDF, ingest tài liệu vào vector database, rồi chạy giao diện Gradio để hỏi đáp.

## Cấu trúc chính

```text
app.py                         # Chạy giao diện Gradio
ingest.py                      # Đọc PDF và tạo Chroma vector database
scripts/download_data.py       # Tải PDF mẫu
src/document_processing/       # Load, clean, split tài liệu
src/vectorstore/               # ChromaDB wrapper
src/llm/                       # Hugging Face LLM
src/rag/                       # Prompt, chain, parser
src/ui/                        # Gradio UI
data_source/generative_ai/     # PDF đầu vào
database/chroma_db/            # Vector database sinh ra sau ingest
```

## Cài đặt local

Tạo môi trường ảo và cài dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Tạo file `.env` từ mẫu:

```bash
copy .env.example .env
```

Nếu model Hugging Face cần token, điền:

```text
HF_TOKEN=your_huggingface_token
```

## Tải dữ liệu PDF

Chạy:

```bash
python scripts/download_data.py
```

PDF sẽ được lưu vào:

```text
data_source/generative_ai/
```

Nếu một số link Google Drive hết hạn hoặc không public, hãy cập nhật lại URL trong `scripts/download_data.py` rồi chạy lại.

## Tạo vector database

Sau khi có PDF, chạy:

```bash
python ingest.py
```

Vector database sẽ được lưu ở:

```text
database/chroma_db/
```

## Chạy ứng dụng

```bash
python app.py
```

Mặc định app chạy tại:

```text
http://127.0.0.1:7860
```

Model Qwen lần đầu chạy sẽ được tải vào cache Hugging Face của máy. Trên Windows, cache thường nằm ở:

```text
C:\Users\ADMIN\.cache\huggingface
```

## Chạy bằng Docker

Build image:

```bash
docker build -t simple-vietnamese-rag .
```

Chạy container:

```bash
docker run --rm -p 7860:7860 --env-file .env -v ./data_source:/app/data_source -v ./database:/app/database -v hf_cache:/root/.cache/huggingface simple-vietnamese-rag
```

Hoặc dùng Docker Compose:

```bash
docker compose up --build
```

Các volume quan trọng:

```text
./data_source:/app/data_source          # PDF đầu vào
./database:/app/database                # ChromaDB
hf_cache:/root/.cache/huggingface       # Cache model Hugging Face
```

## Lưu ý Git

Không commit các file/thư mục sau:

```text
.env
.venv/
database/chroma_db/
models/
```

Các mục này đã được cấu hình trong `.gitignore`.
