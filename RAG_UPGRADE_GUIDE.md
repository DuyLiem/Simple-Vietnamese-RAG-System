# RAG Upgrade Guide

Tai lieu nay la roadmap nang cap he thong Simple Vietnamese RAG System. Muc tieu la huong dan tung buoc de ban tu code lai vao cac file duoc de xuat, khong thay doi truc tiep logic hien tai khi chua can.

## 1. Muc tieu nang cap

He thong hien tai dang co pipeline co ban:

```text
PDF -> clean -> split theo ky tu -> embedding -> ChromaDB -> retriever -> LLM -> Gradio
```

Pipeline muc tieu:

```text
Raw files
-> Detect file type
-> Extract text/table/image
-> OCR neu la tai lieu scan
-> Normalize to Markdown/JSONL
-> Add metadata
-> Semantic chunking
-> Embedding
-> Store in Chroma HNSW
-> Advanced retrieval
-> Rerank
-> Generate answer with citations
-> Evaluate/debug
```

Cac nang cap chinh:

- Chuan hoa PDF/Word/Text thanh Markdown.
- Chuan hoa Excel/CSV thanh JSONL.
- Them OCR cho PDF scan hoac anh chup tai lieu.
- Thiet ke metadata nhieu cap: file, page/section, chunk.
- Dung semantic chunking thay cho chia theo so ky tu co dinh.
- Luu vector vao ChromaDB voi cau hinh HNSW ro rang.
- Them MMR, hybrid search, reranker va citation.
- Them evaluation de do chat luong retrieval va answer.

## 2. File nen tao hoac sua

De giu code gon va de hoc tung phan, nen tach cac module moi nhu sau:

```text
src/document_processing/file_detector.py
src/document_processing/normalizer.py
src/document_processing/ocr.py
src/document_processing/metadata.py
src/document_processing/semantic_splitter.py
src/vectorstore/chroma_store.py
src/rag/retriever.py
src/rag/citation.py
ingest.py
requirements.txt
```

Y nghia tung file:

| File | Muc dich |
|---|---|
| `file_detector.py` | Nhan dien loai file: pdf, scan pdf, docx, txt, xlsx, csv |
| `normalizer.py` | Chuyen tai lieu ve Markdown hoac JSONL |
| `ocr.py` | OCR cho tai lieu scan/image |
| `metadata.py` | Tao va chuan hoa metadata |
| `semantic_splitter.py` | Chia chunk theo ngu nghia |
| `chroma_store.py` | Luu/load ChromaDB voi HNSW |
| `retriever.py` | MMR, hybrid search, reranker |
| `citation.py` | Tao citation/source trong cau tra loi |
| `ingest.py` | Dieu phoi pipeline ingest moi |

## 3. Chuan hoa dau vao

### 3.1 PDF/Word/Text sang Markdown

Markdown dung cho tai lieu dang van ban vi giu duoc cau truc:

```markdown
# Tieu de tai lieu

## 1. Tong quan

Noi dung doan van...

| Metric | Y nghia |
|---|---|
| MAE | Sai so tuyet doi trung binh |
```

Tac dung:

- Giu heading, section, list, table, code block.
- Semantic chunking de hon vi co moc `#`, `##`, `###`.
- LLM doc context tot hon text tho.
- De debug va tai ingest.
- Citation theo section/page chinh xac hon.

File de xuat:

```text
src/document_processing/normalizer.py
```

Class/function nen co:

```python
class MarkdownNormalizer:
    def normalize_pdf(self, path) -> list[NormalizedDocument]:
        ...

    def normalize_text(self, path) -> list[NormalizedDocument]:
        ...

    def normalize_docx(self, path) -> list[NormalizedDocument]:
        ...
```

Output nen co dang:

```python
NormalizedDocument(
    content="## 2.1 Kien truc he thong\n\nPrometheus duoc su dung...",
    metadata={
        "source_file": "report.pdf",
        "source_type": "pdf",
        "page_start": 3,
        "page_end": 4,
        "section_title": "2.1 Kien truc he thong",
        "content_type": "paragraph",
        "language": "vi",
        "extraction_method": "pdf_text",
        "normalized_format": "markdown",
    },
)
```

### 3.2 Excel/CSV sang JSONL

Excel/CSV la du lieu bang, khong nen ep tat ca thanh van ban dai. Moi dong nen thanh mot JSON object.

Vi du JSONL:

```jsonl
{"source_file":"data.xlsx","sheet":"Sales","row":2,"columns":{"month":"Jan","revenue":12000000}}
{"source_file":"data.xlsx","sheet":"Sales","row":3,"columns":{"month":"Feb","revenue":15000000}}
```

Tac dung:

- Giu ro sheet, row, column.
- De filter theo cot, sheet, dong.
- Citation duoc den dung sheet/row.
- Phu hop incremental ingestion vi moi row la mot record.

File de xuat:

```text
src/document_processing/normalizer.py
```

Class/function nen co:

```python
class TableNormalizer:
    def normalize_excel(self, path) -> list[NormalizedDocument]:
        ...

    def normalize_csv(self, path) -> list[NormalizedDocument]:
        ...
```

## 4. OCR cho tai lieu scan

Can phat hien PDF co text layer hay khong:

```text
Neu extract text du dai -> dung pdf_text
Neu text rong/qua it -> dung OCR
```

Thu vien goi y:

- `PaddleOCR`: uu tien cho tieng Viet, chat luong tot.
- `Tesseract`: de tiep can, can cai engine rieng.
- `EasyOCR`: de dung, ho tro nhieu ngon ngu.

File de xuat:

```text
src/document_processing/ocr.py
```

Function nen co:

```python
class OCRProcessor:
    def is_scanned_pdf(self, path) -> bool:
        ...

    def extract_pdf_with_ocr(self, path) -> list[NormalizedDocument]:
        ...
```

Metadata OCR nen co:

```json
{
  "source_type": "pdf_scan",
  "extraction_method": "ocr",
  "ocr_engine": "paddleocr",
  "ocr_confidence": 0.91,
  "page_start": 1,
  "page_end": 1,
  "normalized_format": "markdown"
}
```

## 5. Metadata design

Metadata khong chi co sau khi split. Nen co metadata theo 3 cap:

```text
File metadata -> Page/section metadata -> Chunk metadata
```

### 5.1 File metadata

```json
{
  "source_file": "report.pdf",
  "source_path": "data_source/generative_ai/report.pdf",
  "source_type": "pdf",
  "language": "vi"
}
```

### 5.2 Page/section metadata

```json
{
  "page_start": 3,
  "page_end": 4,
  "section_title": "2.1 Kien truc he thong",
  "content_type": "paragraph",
  "extraction_method": "pdf_text",
  "normalized_format": "markdown"
}
```

### 5.3 Chunk metadata

```json
{
  "chunk_id": "report__section_2_1__chunk_003",
  "chunk_index": 3,
  "chunking_strategy": "semantic",
  "char_count": 850
}
```

Khi luu vao vector DB, moi chunk nen mang metadata tong hop:

```json
{
  "source_file": "report.pdf",
  "source_type": "pdf",
  "page_start": 3,
  "page_end": 4,
  "section_title": "2.1 Kien truc he thong",
  "content_type": "paragraph",
  "extraction_method": "pdf_text",
  "normalized_format": "markdown",
  "chunk_id": "report__section_2_1__chunk_003",
  "chunk_index": 3,
  "chunking_strategy": "semantic"
}
```

File de xuat:

```text
src/document_processing/metadata.py
```

Function nen co:

```python
def build_file_metadata(path) -> dict:
    ...


def merge_metadata(*metadata_parts: dict) -> dict:
    ...


def build_chunk_metadata(document, chunk_index: int) -> dict:
    ...
```

## 6. Semantic chunking

Thay vi chia theo `chunk_size=400`, semantic chunking nen:

- Tach theo heading Markdown truoc.
- Giu nguyen table/list/code block neu co the.
- Dung embedding de tim diem ngat ngu nghia.
- Khong cat ngang mot khai niem.
- Moi chunk ke thua metadata tu document goc.

File de xuat:

```text
src/document_processing/semantic_splitter.py
```

Class nen co:

```python
class SemanticDocumentSplitter:
    def split(self, documents: list[NormalizedDocument]) -> list[Document]:
        ...
```

Co the dung LangChain:

```python
from langchain_experimental.text_splitter import SemanticChunker
```

Luu y: neu dung `SemanticChunker`, co the can them dependency `langchain-experimental`.

Config nen co:

```python
chunking_strategy = "semantic"
semantic_breakpoint_threshold_type = "percentile"
semantic_breakpoint_threshold_amount = 85
```

## 7. ChromaDB voi HNSW

ChromaDB su dung HNSW cho vector index. Nen cau hinh ro collection metadata de de kiem soat.

File can sua:

```text
src/vectorstore/chroma_store.py
```

Cau hinh goi y:

```python
collection_metadata = {
    "hnsw:space": "cosine",
    "hnsw:construction_ef": 200,
    "hnsw:search_ef": 100,
    "hnsw:M": 16,
}
```

Khi tao Chroma:

```python
Chroma.from_documents(
    documents=documents,
    embedding=embedding,
    collection_name=collection_name,
    persist_directory=str(chroma_dir),
    collection_metadata=collection_metadata,
)
```

Thong so:

| Tham so | Y nghia |
|---|---|
| `hnsw:space` | Metric tinh khoang cach: nen dung `cosine` |
| `hnsw:M` | So ket noi moi node trong graph |
| `hnsw:construction_ef` | Do ky luc build index, cao hon thi cham hon nhung index tot hon |
| `hnsw:search_ef` | Do ky luc khi search, cao hon thi chinh xac hon nhung cham hon |

## 8. Retrieval nang cao

Nen lam theo thu tu:

1. MMR retrieval.
2. Metadata filtering.
3. Hybrid search.
4. Reranker.

File de xuat:

```text
src/rag/retriever.py
```

### 8.1 MMR retrieval

Muc tieu: giam cac chunk trung lap, tang da dang context.

```python
retriever = db.as_retriever(
    search_type="mmr",
    search_kwargs={
        "k": 4,
        "fetch_k": 20,
        "lambda_mult": 0.5,
    },
)
```

### 8.2 Metadata filtering

Vi du chi tim trong mot file:

```python
search_kwargs={
    "k": 4,
    "filter": {"source_file": "report.pdf"},
}
```

### 8.3 Hybrid search

Ket hop:

```text
Vector search + BM25 keyword search -> merge results -> rerank
```

Co the tao BM25 index rieng tu chunks da normalize.

### 8.4 Reranker

Lay top 20 chunks tu retriever, sau do rerank de chon top 4.

Model goi y:

- `BAAI/bge-reranker-base`
- `BAAI/bge-reranker-v2-m3`
- Jina reranker
- Cohere Rerank API neu duoc phep dung cloud

## 9. Citation va grounded answer

Cau tra loi nen kem source:

```text
Theo tai lieu `report.pdf`, trang 3, muc "2.1 Kien truc he thong", ...
```

File de xuat:

```text
src/rag/citation.py
```

Function nen co:

```python
def format_source(document) -> str:
    ...


def format_context_with_citations(documents) -> str:
    ...
```

Prompt nen yeu cau:

- Chi tra loi dua tren context.
- Neu khong du thong tin, noi ro khong du du lieu.
- Moi y quan trong nen kem nguon.

## 10. Evaluation

Can tao bo cau hoi test truoc khi toi uu manh.

File/thumuc de xuat:

```text
tests/evaluation/golden_qa.jsonl
scripts/evaluate_retrieval.py
scripts/evaluate_answers.py
```

Vi du `golden_qa.jsonl`:

```jsonl
{"question":"Prometheus dung de lam gi?","expected_source":"giam_sat_ai_grafana_prometheus.pdf","expected_page":2}
{"question":"RMSE co y nghia gi?","expected_source":"cac_thuoc_do_danh_gia_mo_hinh_hoi_quy.pdf","expected_page":5}
```

Metric retrieval:

- Hit Rate
- Recall@k
- MRR
- source accuracy

Metric answer:

- faithfulness
- answer relevancy
- citation accuracy

## 11. UI nang cao

File can sua sau cung:

```text
src/ui/gradio_app.py
```

Tinh nang nen them:

- Hien thi citation/source.
- Hien thi retrieved chunks trong debug mode.
- Cho upload file.
- Cho chon retrieval mode: similarity, MMR, hybrid.
- Cho bat/tat reranker.
- Cho chinh `top_k`.

## 12. Thu tu trien khai khuyen nghi

Nen lam theo thu tu sau de it loi va de test:

1. Tao `NormalizedDocument` schema hoac dung `langchain_core.documents.Document` voi metadata chuan.
2. Viet normalizer cho PDF/Text sang Markdown.
3. Viet normalizer cho Excel/CSV sang JSONL.
4. Them metadata builder.
5. Them OCR cho PDF scan.
6. Them semantic splitter.
7. Sua `ingest.py` de dung normalizer + semantic splitter.
8. Cau hinh ChromaDB voi HNSW.
9. Them MMR retrieval.
10. Them citation trong prompt/output.
11. Them debug UI.
12. Them evaluation scripts.
13. Sau khi co evaluation, moi thu embedding/reranker moi.

## 13. Dependency goi y

Co the can them dan dan, khong nen cai het ngay tu dau:

```text
pymupdf
python-docx
pandas
openpyxl
langchain-experimental
rank-bm25
paddleocr
paddlepaddle
```

Neu may yeu hoac cai PaddleOCR kho, co the bat dau bang PDF text extraction truoc, roi them OCR sau.

## 14. Checklist hoan thanh

- [ ] Tai lieu text duoc normalize thanh Markdown.
- [ ] Excel/CSV duoc normalize thanh JSONL.
- [ ] Metadata co day du file/page/section/chunk.
- [ ] PDF scan duoc phat hien va OCR.
- [ ] Semantic chunking tao chunk co nghia.
- [ ] Chroma collection co HNSW metadata.
- [ ] Retriever ho tro MMR.
- [ ] Cau tra loi co citation.
- [ ] UI co debug source/chunks.
- [ ] Co bo evaluation co ban.