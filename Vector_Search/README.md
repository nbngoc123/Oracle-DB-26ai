# Oracle AI Vector Search – Customer Complaint Semantic Search

Hệ thống tìm kiếm ngữ nghĩa khiếu nại khách hàng sử dụng **Oracle Database 26ai AI Vector Search** kết hợp với mô hình ONNX `multilingual-e5-small`.

---

## Mục lục

- [Kiến trúc tổng thể](#kiến-trúc-tổng-thể)
- [Yêu cầu hệ thống](#yêu-cầu-hệ-thống)
- [Cài đặt môi trường](#cài-đặt-môi-trường)
- [Cấu hình kết nối Database](#cấu-hình-kết-nối-database)
- [Setup Database](#setup-database)
- [Chạy dự án](#chạy-dự-án)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Sử dụng API](#sử-dụng-api)

---

## Kiến trúc tổng thể

```
Khiếu nại (text)
      │
      ▼
ONNX Model (multilingual-e5-small, 384 dims)
      │
      ▼
Vector Embedding (array float32)
      │
      ├──[INSERT]──► Oracle VECTOR column
      │
      └──[SEARCH]──► VECTOR_DISTANCE(COSINE)
                           │
                           ▼
                     Top-K Results + Resolution
                           │
                    ┌──────┴──────┐
                    ▼             ▼
               FastAPI         Gradio UI
               (port 8000)     (port 7860)
```

---

## Yêu cầu hệ thống

| Thành phần | Phiên bản khuyến nghị |
|---|---|
| Oracle Database | 23ai Free / 26ai Free |
| Python | 3.11 |
| Conda | Miniconda3 (khuyến nghị) |
| OS | Windows 10/11 x64 |
| RAM tối thiểu | 4 GB |

> ⚠️ **Lưu ý:** Oracle ONNX Runtime chỉ hỗ trợ Linux. Trên Windows, embedding được tính phía Python bằng `onnxruntime-extensions` rồi mới lưu vào DB — đây là cách đã được cấu hình sẵn trong dự án này.

---

## Cài đặt môi trường

### Cách 1: Dùng Conda (Khuyến nghị)

```bash
# Tạo môi trường conda mới (lưu trên ổ D để tiết kiệm ổ C)
conda create -n oracle_vec python=3.11 -y

# Kích hoạt môi trường
conda activate oracle_vec

# Cài đặt thư viện
pip install -r requirements.txt
```

> Nếu muốn lưu env và pkgs trên ổ D, thêm vào file `~/.condarc`:
> ```yaml
> pkgs_dirs:
>   - D:\conda_pkgs
> envs_dirs:
>   - D:\conda_envs
> ```

---

### Cách 2: Dùng `.env` + `venv`

```bash
# Tạo virtual environment
python -m venv .venv

# Kích hoạt
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS

# Cài thư viện
pip install -r requirements.txt
```

Tạo file `.env` ở thư mục gốc (`Vector_Search/.env`) để ghi đè cấu hình mặc định:

```env
# Oracle Database
DB_USER=dev
DB_PASSWORD=your_password_here
DB_HOST=localhost
DB_PORT=1521
DB_SERVICE=FREEPDB1
DB_POOL_MIN=2
DB_POOL_MAX=10

# App Ports
FASTAPI_PORT=8000
GRADIO_PORT=7860
```

> File `.env` được đọc tự động bởi `pydantic-settings`. Không cần sửa code.

---

## Cấu hình kết nối Database

Thông tin kết nối mặc định (có thể thay qua `.env`):

| Tham số | Giá trị mặc định |
|---|---|
| User | `dev` |
| Host | `localhost` |
| Port | `1521` |
| Service Name | `FREEPDB1` |

---

## Setup Database

### Bước 1 – Tạo bảng

Chạy file DDL để tạo cấu trúc bảng trong schema `DEV`:

```sql
-- Kết nối vào Oracle với user DEV, sau đó chạy:
@"ddl_create_tables.sql"
```

Hoặc copy và paste nội dung file vào SQL Developer / DBeaver.

Các bảng được tạo:

```
COMPLAINT_CATEGORY     – Danh mục loại khiếu nại
CUSTOMER_COMPLAINT     – Khiếu nại khách hàng (có cột CONTENT_EMBEDDING VECTOR)
RESOLUTION_HISTORY     – Lịch sử xử lý khiếu nại
```

Các index thường:

```
IDX_COMPLAINT_CATEGORY  – Lọc theo loại
IDX_COMPLAINT_PRODUCT   – Lọc theo sản phẩm
IDX_COMPLAINT_DATE      – Lọc theo thời gian
IDX_RESOLUTION_COMPLAINT
```

---

### Bước 2 – Nạp dữ liệu mẫu

```sql
@"seed_data_insert.sql"
```

File này insert khoảng **110 khiếu nại mẫu** và lịch sử xử lý tương ứng.

---

### Bước 3 – Sinh Vector Embedding cho dữ liệu mẫu

Sau khi insert dữ liệu, cột `CONTENT_EMBEDDING` vẫn đang `NULL`. Chạy lệnh sau để sinh embedding cho toàn bộ dữ liệu:

```bash
# Kích hoạt môi trường
conda activate oracle_vec

# Di chuyển vào thư mục dự án
cd "Vector_Search"

# Chạy script sinh embedding
python scripts\complaint_rag_onnx.py
```

Script sẽ:
1. Tải ONNX model từ `model/multilingual_e5_small.onnx`
2. Quét tất cả dòng `CONTENT_EMBEDDING IS NULL`
3. Sinh vector 384 chiều và UPDATE vào Oracle

---

### (Tuỳ chọn) Bước 4 – Tạo Vector Index HNSW

Sau khi đã có đủ embedding, bỏ comment và chạy lệnh sau để tăng tốc tìm kiếm:

```sql
CREATE VECTOR INDEX IDX_COMPLAINT_VECTOR ON CUSTOMER_COMPLAINT (CONTENT_EMBEDDING)
  ORGANIZATION NEIGHBOR PARTITIONS
  DISTANCE COSINE
  WITH TARGET ACCURACY 95;
```

---

### Kiểm tra DB sau khi setup

```sql
-- Kiểm tra số lượng dữ liệu
SELECT COUNT(*) FROM CUSTOMER_COMPLAINT;
SELECT COUNT(*) FROM RESOLUTION_HISTORY;

-- Kiểm tra trạng thái Embedding
SELECT
    CASE WHEN CONTENT_EMBEDDING IS NULL THEN 'Chưa có Embedding'
         ELSE 'Đã có Embedding'
    END AS trang_thai,
    COUNT(*) AS so_luong
FROM CUSTOMER_COMPLAINT
GROUP BY CASE WHEN CONTENT_EMBEDDING IS NULL THEN 'Chưa có Embedding'
              ELSE 'Đã có Embedding' END;

-- Kiểm tra số chiều vector (phải ra 384)
SELECT COMPLAINT_ID,
       VECTOR_DIMENSION_COUNT(CONTENT_EMBEDDING) AS so_chieu
FROM CUSTOMER_COMPLAINT
WHERE CONTENT_EMBEDDING IS NOT NULL
FETCH FIRST 5 ROWS ONLY;
```

---

## Chạy dự án

```bash
# Kích hoạt môi trường
conda activate oracle_vec

# Di chuyển vào thư mục dự án
cd "Vector_Search"

# Khởi động toàn bộ hệ thống (FastAPI + Gradio)
python run.py
```

Sau khi khởi động:

| Dịch vụ | URL |
|---|---|
| Gradio UI | http://localhost:7860 |
| FastAPI Swagger | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

---

## Cấu trúc thư mục

```
Vector_Search/
├── app/
│   ├── core/
│   │   ├── config.py          # Cấu hình ứng dụng (đọc từ .env)
│   │   ├── database.py        # Oracle Connection Pool
│   │   └── embedder.py        # ONNX Embedding Engine
│   ├── schemas/
│   │   └── complaint.py       # Pydantic Request / Response models
│   ├── services/
│   │   └── semantic_search.py # Business logic + Metrics
│   ├── routers/
│   │   └── complaints.py      # API Router
│   └── main.py                # FastAPI App + Lifespan
├── ui/
│   └── gradio_app.py          # Gradio UI (4 tabs)
├── model/
│   └── multilingual_e5_small.onnx  # ONNX Model (Oracle Augmented)
├── scripts/
│   ├── complaint_rag_onnx.py  # Script sinh & tìm kiếm embedding
│   ├── connect_oracle.py      # Test kết nối DB
│   └── test_api.py            # Test API
├── .env                       # Cấu hình môi trường (tự tạo)
├── requirements.txt           # Danh sách thư viện
└── run.py                     # Entry point khởi động hệ thống
```

---

## Sử dụng API

### POST `/api/v1/semantic-search/complaints`

Tìm kiếm khiếu nại tương tự theo nội dung ngữ nghĩa.

**Request:**
```json
{
  "content": "Ứng dụng không đăng nhập được sau khi cập nhật",
  "product_filter": "Mobile Banking App",
  "category_filter": null,
  "top_k": 5
}
```

**Response:**
```json
{
  "results": [
    {
      "complaint_id": 95,
      "product_name": "Mobile Banking App",
      "category_name": "Ứng dụng Mobile Banking",
      "complaint_content": "...",
      "similarity_score": 0.8927,
      "vector_distance": 0.1073,
      "resolution_content": "Đã phối hợp kỹ thuật khắc phục lỗi...",
      "resolution_result": "Thành công"
    }
  ],
  "metrics": {
    "query_time_ms": 56.3,
    "embedding_time_ms": 11.9,
    "db_query_time_ms": 44.1,
    "model_name": "multilingual-e5-small (Oracle Augmented)",
    "vector_dimension": 384,
    "total_found": 5
  },
  "suggestion": {
    "suggested_action": "Đã phối hợp bộ phận kỹ thuật...",
    "confidence": 0.8927,
    "based_on_complaint_id": 95
  }
}
```

### POST `/api/v1/semantic-search/complaints/sync-embeddings`

Đồng bộ embedding cho các dòng mới chưa có vector (chạy ngầm).

---

## Ghi chú kỹ thuật

- **Model**: `multilingual-e5-small` phiên bản Oracle Augmented — đã tích hợp sẵn Tokenizer (SentencePiece) vào bên trong file ONNX.
- **Cách load**: Dùng `onnxruntime-extensions` để đọc custom op `SentencepieceTokenizer`.
- **Tiền tố E5**: Văn bản tài liệu dùng `passage: ...`, câu truy vấn dùng `query: ...` theo chuẩn của model E5.
- **Distance**: `COSINE` — similarity_score = `1 - distance` (càng gần 1 càng giống).
