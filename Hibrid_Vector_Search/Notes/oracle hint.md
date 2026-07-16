Phần này thực chất nói về **Oracle Hint (gợi ý cho Optimizer)**. Nếu bạn từng dùng SQL Server thì nó rất giống:

* `WITH (INDEX(...))`
* `FORCESEEK`
* `OPTION (LOOP JOIN)`
* `OPTION (HASH JOIN)`

Tức là **ép Optimizer thực hiện theo cách mình muốn**, thay vì để nó tự quyết định.

---

# Tại sao Oracle cần Hint?

Bình thường Oracle sẽ tự quyết định.

Ví dụ query

```sql
SELECT name
FROM galaxies
ORDER BY VECTOR_DISTANCE(...)
FETCH FIRST 3 ROWS ONLY;
```

Oracle sẽ cân nhắc

```
Có nên dùng HNSW Index?

Hay Full Scan?

Hay Exact Search?

Hay Pre-filter?

Hay In-filter?
```

rồi chọn cái có **Cost nhỏ nhất**.

---

Nhưng đôi khi bạn biết rõ hơn Optimizer.

Ví dụ

```
Optimizer

↓

Table Scan
```

Trong khi bạn biết

```
HNSW

↓

nhanh hơn
```

Lúc đó dùng Hint.

---

# 1. VECTOR_INDEX_SCAN

Đây là hint đơn giản nhất.

```sql
SELECT /*+ VECTOR_INDEX_SCAN(galaxies) */
name
FROM galaxies
ORDER BY VECTOR_DISTANCE(...)
FETCH FIRST 3 ROWS ONLY;
```

Ý nghĩa

```
Optimizer

↓

Hãy ưu tiên dùng HNSW Vector Index.
```

Giống SQL Server

```sql
WITH(INDEX(IX_Embedding))
```

---

# 2. NO_VECTOR_INDEX_SCAN

```sql
SELECT /*+ NO_VECTOR_INDEX_SCAN(galaxies) */
...
```

Ý nghĩa

```
Đừng dùng Vector Index.
```

Oracle sẽ cân nhắc

```
Full Scan

↓

Exact Search
```

---

## Nhưng Oracle ghi chú một điều rất quan trọng

Hint

```
NO_VECTOR_INDEX_SCAN
```

**không phải mệnh lệnh bắt buộc**.

Nó chỉ là

```
Hint

↓

Optimizer có thể nghe

hoặc

không nghe
```

Đây là đặc điểm chung của Oracle Hint.

---

# Muốn chắc chắn Exact Search?

Oracle bảo dùng

```sql
FETCH EXACT FIRST 3 ROWS ONLY
```

Ví dụ

```sql
SELECT name
FROM galaxies
ORDER BY VECTOR_DISTANCE(...)
FETCH EXACT FIRST 3 ROWS ONLY;
```

Lệnh này có nghĩa

```
Không ANN

↓

Không HNSW

↓

Không IVF

↓

Exact Search
```

---

# 3. VECTOR_INDEX_TRANSFORM

Đây mới là phần nâng cao.

Nó không chỉ nói

```
Có dùng Index không?
```

Mà còn nói

```
Dùng theo cách nào?
```

Ví dụ

```sql
SELECT /*+
VECTOR_INDEX_TRANSFORM(
    galaxies
    galaxies_hnsw_idx
    in_filter_with_join_back
)
*/
...
```

Nghĩa là

```
Optimizer

↓

Nếu dùng HNSW

↓

hãy dùng

IN FILTER

+

JOIN BACK
```

---

## Oracle có những lựa chọn gì?

### PRE_FILTER_WITH_JOIN_BACK

```
WHERE

↓

lọc trước

↓

HNSW

↓

Join-back
```

---

### PRE_FILTER_WITHOUT_JOIN_BACK

```
WHERE

↓

lọc trước

↓

HNSW

↓

không Join-back
```

---

### IN_FILTER_WITH_JOIN_BACK

```
HNSW

↓

candidate

↓

WHERE

↓

Join-back
```

---

### IN_FILTER_WITHOUT_JOIN_BACK

```
HNSW

↓

candidate

↓

WHERE

↓

không Join-back
```

---

### POST_FILTER_WITHOUT_JOIN_BACK

Cái này chủ yếu dùng cho IVF.

Ý tưởng

```
HNSW/IVF

↓

Top candidate

↓

mới WHERE
```

Khác với

```
In-filter

↓

WHERE

ngay trong lúc search
```

---

# Ví dụ

```sql
SELECT /*+
VECTOR_INDEX_TRANSFORM(
galaxies
galaxies_ivf_idx
pre_filter_without_join_back
)
*/
```

Oracle sẽ cố gắng tạo Execution Plan

```
WHERE

↓

lọc

↓

IVF

↓

không Join-back
```

---

# Nếu không ghi filtertype?

Ví dụ

```sql
VECTOR_INDEX_TRANSFORM(galaxies)
```

Oracle hiểu là

```
Được phép dùng

PRE FILTER

IN FILTER

POST FILTER

↓

cái nào Cost thấp nhất
```

---

# NO_VECTOR_INDEX_TRANSFORM

```sql
SELECT /*+
NO_VECTOR_INDEX_TRANSFORM(galaxies)
*/
```

Có nghĩa

```
Không áp dụng các Query Transformation
```

Oracle sẽ quay về cách tối ưu bình thường.

---

# Tại sao phải có Hint này?

Ví dụ

Bảng

```
100 triệu vector
```

WHERE

```sql
doc_id=5
```

chỉ còn

```
50 vector
```

Bạn biết chắc

```
PRE FILTER

↓

nhanh nhất
```

Nhưng Optimizer

lại chọn

```
IN FILTER
```

Lúc đó bạn có thể ép

```sql
VECTOR_INDEX_TRANSFORM(
...
PRE_FILTER_WITH_JOIN_BACK
)
```

để kiểm thử hoặc tối ưu hiệu năng.

---

# Bảng nội bộ VECTOR$... là gì?

Trong tài liệu có câu:

```
VECTOR$<index>$HNSW_ROWID_VID_MAP
```

Đây là bảng Oracle tự sinh khi tạo HNSW.

Nó giống

```
VectorID

↓

ROWID
```

để

```
HNSW

↓

tìm Vector

↓

đổi sang RowID

↓

đọc Table
```

---

# Tổng kết

Bạn có thể nhớ các Hint theo bảng sau:

| Hint                        | Mục đích                                                                              | Tương tự SQL Server                                             |
| --------------------------- | ------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `VECTOR_INDEX_SCAN`         | Ưu tiên dùng HNSW Vector Index                                                        | `WITH (INDEX(...))`                                             |
| `NO_VECTOR_INDEX_SCAN`      | Hạn chế dùng Vector Index (không đảm bảo tuyệt đối)                                   | Gần giống tránh dùng index, nhưng Oracle vẫn có thể bỏ qua hint |
| `FETCH EXACT FIRST`         | Bắt buộc Exact Search, không dùng ANN                                                 | Không có tương đương trực tiếp                                  |
| `VECTOR_INDEX_TRANSFORM`    | Ép Optimizer chọn chiến lược `PRE_FILTER`, `IN_FILTER`, `POST_FILTER`, `JOIN_BACK`... | Gần giống việc dùng các hint để ép join/order trong SQL Server  |
| `NO_VECTOR_INDEX_TRANSFORM` | Không áp dụng các chuyển đổi tối ưu cho Vector Index                                  | Gần giống vô hiệu hóa một nhóm tối ưu hóa                       |

Điểm quan trọng nhất là **Oracle phân biệt hai mức điều khiển**:

1. **Có dùng Vector Index hay không?** → `VECTOR_INDEX_SCAN`.
2. **Nếu đã dùng Vector Index thì thực thi theo chiến lược nào?** → `VECTOR_INDEX_TRANSFORM`.

Đó là lý do Oracle tách thành hai nhóm hint khác nhau. Đây cũng là điểm khác với SQL Server, nơi việc ép dùng index và chiến lược thực thi thường được điều khiển bằng các hint riêng nhưng không chia rõ thành hai tầng như Oracle AI Vector Search.
