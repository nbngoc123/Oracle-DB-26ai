Trong Oracle AI Vector Search có **3 kiểu tìm kiếm chính** thường được nhắc đến:

1. **Keyword Search** (tìm theo từ khóa)
2. **Semantic Search** (tìm theo ngữ nghĩa bằng vector)
3. **Hybrid Vector Search** (kết hợp cả hai)

Điểm khác nhau nằm ở **loại dữ liệu người dùng nhập vào** và **mục tiêu tìm kiếm**.

---

# 1. Keyword Search (Tìm kiếm từ khóa)

Đây là kiểu tìm kiếm truyền thống.

Oracle sử dụng:

* Text Index (Oracle Text)
* B-Tree Index
* Full Text Search

**Không sử dụng vector.**

Ví dụ dữ liệu:

| id | doc                                              |
| -- | ------------------------------------------------ |
| 1  | Oracle AI Database supports vector search        |
| 2  | Machine learning is widely used today            |
| 3  | Oracle Database 26ai introduces AI Vector Search |

Người dùng nhập:

```text
Oracle Database
```

Oracle sẽ tìm các tài liệu chứa đúng hoặc gần đúng các từ:

```text
Oracle
Database
```

Kết quả:

```
✓ Oracle AI Database supports vector search
✓ Oracle Database 26ai introduces AI Vector Search
```

---

### Khi nào dùng?

Ví dụ:

* Tìm mã sản phẩm

```
RTX4090
```

* Tìm mã sinh viên

```
N22DCCN001
```

* Tìm tên file

```
report.pdf
```

* Tìm email

```
abc@gmail.com
```

Các trường hợp này **không cần hiểu ý nghĩa**, chỉ cần khớp chuỗi.

---

# 2. Semantic Search (Tìm kiếm ngữ nghĩa)

Đây là điểm mạnh của AI Vector Search.

Người dùng nhập:

```
How can I reduce database query latency?
```

Oracle sẽ:

```
Text
      ↓
Embedding Model
      ↓
Query Vector
      ↓
HNSW / IVF Index
      ↓
Nearest Neighbor Search
```

Nó không quan tâm từ nào giống.

Nó quan tâm:

> **Ý nghĩa có giống không?**

Ví dụ dữ liệu

```
Document A

Improve SQL performance using indexes.
```

```
Document B

Speed up database queries with indexing.
```

Người dùng hỏi

```
How to make SQL faster?
```

Không có từ nào giống hoàn toàn.

Nhưng embedding rất gần.

Oracle vẫn trả về

```
A
B
```

---

### Khi nào dùng?

Ví dụ:

Chatbot

```
Làm sao tăng tốc truy vấn?
```

Tài liệu

```
Optimize SQL query performance...
```

Không có từ

```
tăng tốc
```

Nhưng Oracle vẫn tìm được.

---

# 3. Hybrid Search

Hybrid =

```
Keyword Search

+

Semantic Search
```

Oracle chạy **cả hai** rồi kết hợp điểm số (score) để xếp hạng kết quả.

Ví dụ

Database

| ID | Title                            |
| -- | -------------------------------- |
| 1  | Oracle AI Database               |
| 2  | Introduction to Machine Learning |
| 3  | Oracle Vector Search Tutorial    |

Người dùng nhập

```
Oracle machine learning
```

Keyword Search

tìm được

```
Oracle AI Database

Oracle Vector Search
```

Semantic Search

tìm được

```
Introduction to Machine Learning
```

Hybrid

gộp lại

```
Oracle AI Database

Oracle Vector Search

Introduction to Machine Learning
```

Sau đó Oracle tính điểm cuối cùng.

---

# Vì sao cần Hybrid?

Giả sử bạn có tài liệu

```
Oracle AI Database supports RAG.
```

Người dùng hỏi

```
Oracle Retrieval-Augmented Generation
```

Keyword

```
Oracle
```

khớp

nhưng

```
Retrieval-Augmented Generation
```

không xuất hiện.

Semantic

lại hiểu

```
RAG

=

Retrieval-Augmented Generation
```

Hybrid sẽ trả tài liệu đó lên rất cao.

---

# Ví dụ thực tế

## Website bán hàng

Người dùng tìm

```
iPhone 15 Pro
```

Keyword rất quan trọng.

Không ai muốn AI trả

```
Samsung Galaxy S25
```

vì "điện thoại cao cấp".

→ Chủ yếu dùng Keyword.

---

## Chatbot tài liệu

Người dùng hỏi

```
Làm sao tạo vector index?
```

Tài liệu ghi

```
Create HNSW vector index...
```

Keyword có thể không đủ.

Semantic sẽ tìm được.

---

## Thư viện pháp luật

Người dùng nhập

```
Luật đất đai 2024 quyền sử dụng đất
```

Cần:

* đúng từ khóa "Luật đất đai"
* hiểu ngữ nghĩa "quyền sử dụng đất"

→ Hybrid là phù hợp.

---

# Oracle Hybrid Search hoạt động như thế nào?

Oracle thực hiện theo ý tưởng:

```
                 User Query
                     │
         ┌───────────┴───────────┐
         │                       │
         ▼                       ▼
 Keyword Search          Embedding Model
         │                       │
         ▼                       ▼
  Oracle Text              Query Vector
         │                       │
         ▼                       ▼
 Keyword Results         Vector Index (HNSW/IVF)
         │                       │
         └───────────┬───────────┘
                     ▼
             Merge + Re-ranking
                     ▼
              Final Top-K Results
```

Tức là Oracle **không chọn một trong hai**, mà **chạy cả hai song song**, sau đó hợp nhất và xếp hạng lại.

---

# So sánh ba loại

| Tiêu chí          | Keyword Search               | Semantic Search                | Hybrid Search                                           |
| ----------------- | ---------------------------- | ------------------------------ | ------------------------------------------------------- |
| Dùng Vector       | ❌                            | ✅                              | ✅                                                       |
| Dùng Oracle Text  | ✅                            | ❌                              | ✅                                                       |
| Hiểu ngữ nghĩa    | ❌                            | ✅                              | ✅                                                       |
| Tìm đúng từ khóa  | ✅                            | Không phải lúc nào cũng vậy    | ✅                                                       |
| Tìm từ đồng nghĩa | ❌                            | ✅                              | ✅                                                       |
| Tốc độ            | Nhanh                        | Nhanh (có HNSW/IVF)            | Chậm hơn một chút do kết hợp hai kết quả                |
| Phù hợp           | Mã sản phẩm, tên file, email | Chatbot, RAG, hỏi đáp tài liệu | Enterprise Search, tìm kiếm tài liệu, hệ thống tri thức |

## Nên dùng khi nào?

* **Keyword Search**: khi người dùng cần tìm **chính xác chuỗi hoặc từ khóa** (mã đơn hàng, tên người, mã sản phẩm, email...).
* **Semantic Search**: khi người dùng diễn đạt bằng nhiều cách khác nhau và bạn muốn hệ thống **hiểu ý nghĩa** (chatbot, RAG, FAQ, tìm tài liệu liên quan).
* **Hybrid Search**: khi vừa cần **độ chính xác của từ khóa**, vừa cần **khả năng hiểu ngữ nghĩa**. Đây cũng là lựa chọn phổ biến nhất cho các hệ thống tìm kiếm tài liệu doanh nghiệp vì cân bằng được cả hai yếu tố.
