# Oracle AI Hybrid Document Retrieval

Hệ thống tra cứu văn bản quy phạm pháp luật ngân hàng sử dụng công nghệ tìm kiếm tiên tiến nhất của **Oracle Database 26ai**. Dự án triển khai đồng thời 3 phương pháp tìm kiếm: **Keyword Search**, **Semantic Vector Search**, và **Hybrid Search (kết hợp bằng thuật toán RRF)**.

---

## 🎯 Tính năng nổi bật

### 1. Ba phương pháp tìm kiếm
- **🔤 Keyword Search:** Tìm kiếm chính xác theo từ khóa truyền thống (Oracle SQL `LIKE` / `DBMS_LOB.INSTR`). Phù hợp để tra cứu số hiệu văn bản (VD: `15/2024/TT-NHNN`).
- **🧠 Vector Search:** Tìm kiếm ngữ nghĩa sử dụng Oracle AI Vector Search và mô hình ONNX `multilingual-e5-small`. Có khả năng hiểu ý định người dùng, hỗ trợ từ đồng nghĩa và câu hỏi tự nhiên.
- **⚡ Hybrid Search (RRF):** Kết hợp cả hai phương pháp trên bằng thuật toán **Reciprocal Rank Fusion (RRF, với k=60)**, giúp chuẩn hóa điểm số khác hệ quy chiếu và trả về kết quả toàn diện nhất.

### 2. Các Module nghiệp vụ (Gradio UI)
- **📊 Bảng So Sánh:** Chạy song song 3 phương pháp tìm kiếm trên cùng một câu hỏi để đánh giá độ chính xác, tốc độ và recall.
- **🏦 Banking Policy & Regulatory Assistant:** Tra cứu quy định từ Thông tư, Nghị định.
- **📈 Customer Intelligence & Sales Agent:** Trợ lý hỗ trợ kinh doanh tìm kiếm các quy định về dịch vụ, sản phẩm.
- **✅ Compliance & Regulatory Reporting:** Tra cứu quy định tuân thủ và mẫu biểu báo cáo định kỳ.

---

## ⚙️ Yêu cầu hệ thống

- **Database:** Oracle Database 23ai Free / 26ai Free.
- **Python:** 3.11
- **Môi trường:** Miniconda3 (khuyến nghị).

---

## 🛠️ Hướng dẫn Cài đặt

### Cách 1: Dùng Conda (Khuyến nghị)
Hệ thống sử dụng chung môi trường conda của dự án Vector Search:

```bash
# Tạo môi trường conda mới
conda create -n oracle_vec python=3.11 -y

# Kích hoạt môi trường
conda activate oracle_vec

# Cài đặt thư viện
pip install -r requirements.txt
```

### Cách 2: Dùng Virtual Environment (.venv) & File .env
Nếu không muốn dùng Conda, có thể tạo môi trường `.venv` độc lập:

```bash
# Khởi tạo môi trường ảo (Virtual Env)
python -m venv .venv

# Kích hoạt (Windows)
.venv\Scripts\activate
# Hoặc trên Linux/Mac
# source .venv/bin/activate

# Cài đặt thư viện
pip install -r requirements.txt
```

Nếu muốn ghi đè cấu hình DB mặc định, có thể tạo một file `.env` ở thư mục gốc (`Hibrid_Vector_Search/.env`):
```env
# Mẫu file .env (Tuỳ chọn)
DB_USER=dev
DB_PASSWORD=your_password_here
DB_HOST=localhost
DB_PORT=1521
DB_SERVICE=FREEPDB1

FASTAPI_PORT=8001
GRADIO_PORT=7861
```
*(Hệ thống sẽ tự động dùng thông tin trong file `.env` này nếu nó tồn tại).*

### Bước 2: Cấu hình kết nối DB
Cấu hình nằm trong file `app/core/config.py` hoặc sử dụng file `.env` (nếu có):
- **User:** `dev`
- **Password:** `thanhno1303` (mặc định)
- **Host:** `localhost:1521`
- **Service Name:** `FREEPDB1`

---

## 🗄️ Setup Database

Di chuyển vào thư mục dự án và thực hiện các script sau trong schema `dev` của Oracle DB:

### 1. Tạo cấu trúc bảng (DDL)
Chạy script `ddl_create_tables.sql` để khởi tạo bảng `REGULATORY_DOCUMENT`. Bảng này lưu trữ siêu dữ liệu văn bản và cột `CONTENT_EMBEDDING` định dạng `VECTOR`.
```sql
@"d:\Airflow\INDA\Oracle DB ai26\Hibrid_Vector_Search\ddl_create_tables.sql"
```

### 2. Nạp dữ liệu mẫu
Chạy script `seed_data_insert.sql` để nạp các văn bản quy phạm pháp luật (Thông tư, Nghị định) vào DB:
```sql
@"d:\Airflow\INDA\Oracle DB ai26\Hibrid_Vector_Search\seed_data_insert.sql"
```

---

## 🚀 Chạy Dự án

Sau khi nạp dữ liệu xong, bật ứng dụng:

```bash
# Đảm bảo đang ở môi trường conda
conda activate oracle_vec

# Di chuyển đến thư mục
cd "d:\Airflow\INDA\Oracle DB ai26\Hibrid_Vector_Search"

# Chạy server
python run.py
```

Ứng dụng khởi chạy 2 dịch vụ song song:
1. **Gradio UI:** `http://localhost:7861`
2. **FastAPI Swagger:** `http://localhost:8001/docs`

> **Lưu ý Quan Trọng:** Ngay sau khi bật server, nếu dữ liệu chưa có Vector, hãy gọi API tự động đồng bộ (hoặc truy cập URL bên dưới để hệ thống sinh Vector từ nội dung):
> ```bash
> curl -X POST http://localhost:8001/api/v1/hybrid-search/documents/sync-embeddings
> ```
> *Hệ thống sẽ chạy ngầm và gọi mô hình ONNX để tính Embedding cập nhật ngược lại vào Oracle Database.*

---

## 📂 Cấu trúc thư mục

```text
Hibrid_Vector_Search/
├── app/
│   ├── core/
│   │   ├── config.py         # Cấu hình môi trường và DB
│   │   ├── database.py       # Khởi tạo Oracle Connection Pool
│   │   └── embedder.py       # Mã hóa văn bản thành Vector bằng ONNX
│   ├── routers/
│   │   └── documents.py      # Endpoints REST API
│   ├── schemas/
│   │   └── document.py       # Pydantic schemas (Request/Response)
│   └── services/
│       ├── keyword_search.py # Xử lý truy vấn SQL thuần túy
│       ├── vector_search.py  # Xử lý truy vấn VECTOR_DISTANCE(COSINE)
│       └── hybrid_search.py  # Kết hợp bằng thuật toán RRF
├── model/                    # Chứa mô hình multilingual_e5_small.onnx
├── scripts/                  # Chứa script test tự động
├── ui/
│   └── gradio_app.py         # Mã nguồn của 4 Tab giao diện
├── ddl_create_tables.sql     # Script tạo Database
├── seed_data_insert.sql      # Script nạp văn bản
├── requirements.txt          # Thư viện phụ thuộc
└── run.py                    # Khởi chạy tổng hệ thống
```

---

## 🧪 Kiểm thử API (Test Script)

Dự án cung cấp sẵn script test 8 câu hỏi tình huống trên cả 3 phương pháp.
Chạy script:
```bash
python scripts\test_api.py
```
 có thể xem điểm `keyword_score`, `vector_score`, thời gian tìm kiếm, và cách điểm kết hợp RRF `combined_score` được tính toán cho mỗi câu truy vấn.



### 📊 Đánh giá Test 3 phương pháp:

| Query | Keyword Search | Vector Search | Hybrid Search | Kết quả |
|---|---|---|---|---|
| *"Thông tư 15 quy định gì về báo cáo?"* | ❌ Không tìm thấy | ✅ Tìm thấy 3 KQ (Top: `11/2023`, `15/2024`) | ✅ Tìm thấy 3 KQ | Vector/Hybrid hiểu câu hỏi không theo khuôn mẫu |
| *"Quy định về thời hạn gửi báo cáo giao dịch"* | ❌ Không tìm thấy | ✅ Tìm thấy 3 KQ (Top: `22/2023`) | ✅ Tìm thấy 3 KQ | Vector search hiểu tốt cụm từ đồng nghĩa |
| *"Văn bản nào điều chỉnh quy trình báo cáo NHNN?"* | ❌ Không tìm thấy | ✅ Tìm thấy 3 KQ | ✅ Tìm thấy 3 KQ | Hybrid kết hợp Rank RRF chính xác |

- **Keyword Search**: Bị "zero results" trong bài test này vì đây là tìm câu hỏi tự nhiên (dài). Nếu tìm chính xác mã như `"15/2024/TT-NHNN"` thì sẽ ra.
- **Vector Search**: Hiểu rất tốt câu hỏi bằng ngôn ngữ tự nhiên. 
- **Hybrid (RRF)**: Do Keyword=0 nên lấy Rank 100% từ Vector. Điểm RRF giảm dần từ Rank 1 `1/(60+1) = 0.0163` đến Rank 2 `1/(60+2) = 0.0161`.

### 🚀 Giao diện UI đã chia 4 Tab:
Hệ thống cũng đang chạy UI ở cổng `7861` với 4 Tab theo đúng yêu cầu Use-case:
1. **So sánh 3 phương pháp**: Có sẵn bảng so sánh.
2. **Banking Policy & Regulatory Assistant**: Tìm Thông tư, Nghị định.
3. **Customer Intelligence & Sales Agent**: Tối ưu tìm quy định về SP/DV.
4. **Compliance & Regulatory Reporting**: Trợ lý tuân thủ, báo cáo NHNN.

Truy cập API tại: http://localhost:8001/docs
Truy cập UI tại: http://localhost:7861

Hệ thống Vector / Hybrid Search chuẩn bị cho RAG Document Management đã sẵn sàng hoàn toàn!