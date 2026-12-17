# DATABASE CODING RULES

## 5.1. Technology

- PostgreSQL
- Migration tool: Flyway hoặc Liquibase (chọn một)
- Database naming: snake_case

## 5.2. Naming conventions

| Thành phần  | Quy tắc          | Ví dụ                   |
| ----------- | ---------------- | ----------------------- |
| Table       | snake_case       | transactions            |
| Column      | snake_case       | transaction_id          |
| Primary key | id               | id                      |
| Foreign key | table_id         | transaction_id          |
| Index       | idx_table_column | idx_transactions_status |
| Unique      | uk_table_column  | uk_users_email          |

## 5.3. Database design

- Mỗi bảng phải có Primary Key.
- Foreign Key phải được xác định rõ.
- Sử dụng NOT NULL khi nghiệp vụ yêu cầu.
- Không lưu nhiều giá trị không liên quan trong một cột.
- Hạn chế lưu JSONB nếu dữ liệu cần query thường xuyên và có cấu trúc ổn định.
- Phân biệt rõ timestamp và date.
- Lưu thời gian theo UTC và thống nhất cách chuyển đổi khi hiển thị.
- Tiền tệ phải sử dụng NUMERIC/DECIMAL, không dùng FLOAT/REAL.
- Phải xác định precision và scale phù hợp cho dữ liệu tiền.
- Có created_at, updated_at cho các bảng nghiệp vụ phù hợp.
- Không xóa dữ liệu giao dịch tài chính tùy tiện.

## 5.4. Query rules

- Không SELECT \* trong truy vấn production.
- Không truy vấn không có điều kiện giới hạn khi dữ liệu lớn.
- Phải có index cho các trường thường xuyên tìm kiếm phù hợp.
- Không tạo index tràn lan.
- Kiểm tra execution plan với truy vấn quan trọng.
- Tránh N+1 query.
- Sử dụng batch insert/update khi phù hợp.
- Sử dụng transaction đúng phạm vi.
- Có timeout và giới hạn truy vấn khi cần thiết.

## 5.5. Database memory management

- Không fetch toàn bộ dữ liệu lớn vào application memory.
- Dùng pagination.
- Dùng cursor hoặc streaming khi cần xử lý dữ liệu lớn.
- Thiết lập connection pool hợp lý.
- Kiểm soát số connection đồng thời.
- Theo dõi slow query.
- Theo dõi cache và memory của PostgreSQL.
- Không tự ý tăng shared_buffers hoặc work_mem trên production.
- Không giữ transaction mở lâu.
- Tránh tạo các truy vấn sort/hash lớn không được kiểm soát.

## 5.6. Migration rules

- Không sửa migration đã chạy trên môi trường dùng chung.
- Mỗi thay đổi schema phải có migration mới.
- Migration phải được review.
- Không thay đổi schema trực tiếp trên production.
- Phải có chiến lược rollback hoặc forward-fix.
- Không lưu dữ liệu nhạy cảm thật trong migration seed.

---