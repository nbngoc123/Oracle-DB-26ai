In-filter  => lọc trong index
Pre-filter => lọc trước khi index

2 cái này sẽ thực hiện trước hoặc sau HNSW index

No Join-back => đọc luôn bảng data từ đầu trước bước HNSW ko thực hiện quay lại lấy data 
Join-back => ngược lại HNSW index vì ko lưu data đó nên nó phải quay lại bảng để lấy


1. Pre-filter
Lọc sơ bộ trước khi tạo index

2. In-filter
Lọc trong quá trình tạo index

3. No Join-back
Không cần join với bảng gốc (chỉ trả về Rowid)

4. Join-back
Cần join với bảng gốc (trả về toàn bộ cột)



Bảng VECTOR$DOCS_HNSW_IDX3$HNSW_ROWID_VID_MAP là gì?
Đây là bảng nội bộ do Oracle tự tạo khi bạn tạo HNSW index.

Nó lưu ánh xạ:
Vector ID	RowID của bảng DOC_CHUNKS
1	AAABCD...
2	AAABCE...
3	AAABCF...

Nhờ bảng này:

HNSW chỉ cần quản lý Vector ID trong đồ thị.
Khi tìm được một vector phù hợp, Oracle tra bảng ánh xạ để biết RowID tương ứng trong DOC_CHUNKS, rồi mới đọc dữ liệu của hàng đó.


Oracle Hint (gợi ý cho Optimizer)

Tức là ép Optimizer thực hiện theo cách mình muốn, thay vì để nó tự quyết định.




- exact similarity search: dùng exact

SELECT bookId, paragraphId, sentence
FROM books
ORDER BY vector_distance(sentence_embedding, :sentence_query_vector)
FETCH EXACT FIRST 2 PARTITIONS BY bookId, 3 PARTITIONS BY paragraphId, 4 ROWS ONLY;

- approximate similarity search: dùng fisrt
SELECT bookId, paragraphId, sentence
FROM books
ORDER BY vector_distance(sentence_embedding, :sentence_query_vector)
FETCH FIRST 2 PARTITIONS BY bookId, 3 PARTITIONS BY paragraphId, 4 ROWS ONLY
WITH TARGET ACCURACY 90;


