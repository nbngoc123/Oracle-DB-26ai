Sau khi tạo một chỉ mục vectơ lai (hybrid  vector search index), có năm khả năng để sử dụng chỉ mục bằng cách truy vấn nó trong nhiều chế độ tìm kiếm:
1. Ngữ nghĩa thuần túy trong chế độ tài liệu
2. Ngữ nghĩa thuần túy trong Chế độ Chunk
3. Từ khóa thuần túy trong chế độ tài liệu
4. Từ khóa và ngữ nghĩa trong chế độ tài liệu
5. Từ khóa và ngữ nghĩa trong Chế độ Chunk

về hybrid search sẽ kết hợp cả keywords và vectors oracle họ gộp lại kết quả để đánh giá

mà chẳng hạn Similarity search và extract search truyền thống có cách quyết định kết quả riêng như ranking hoặc bên truyền thống là keyword score vì thế mà sinh ra vấn đề là các metrics này khác nhau và không thể dùng. Nên phải chuẩn hóa lại các metrics này

hướng tiếp cận của họ là đề xuất ra chuẩn hóa và kết hợp 2 metrics đó lại sau đó sử dụng một loại các phương pháp search_scorer như RSF, RRF, WRRF để đánh giá điểm tìm kiếm "hợp nhất" kết hợp từ cả kết quả tìm kiếm từ khóa và ngữ nghĩa. Ngoài ra họ còn đưa score_calc để ta có thể tự triển khai riêng phép tính tùy chỉnh của riêng mình





