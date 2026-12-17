# AI-BANK-15 – ENGINEERING CODING STANDARDS

**Version:** 1.0\
**Role Owner:** Tech Lead\
**Project:** Transaction Reconciliation Exception Resolver\
**Technology Stack:**

- Frontend: Angular + TypeScript
- Backend: Java + Microservices
- AI: Python
- Database: PostgreSQL

---

# PART 1 – GENERAL ENGINEERING RULES

## 1.1. Quy tắc đặt tên

| Thành phần      | Quy tắc          | Ví dụ                 |
| --------------- | ---------------- | --------------------- |
| Class           | PascalCase       | TransactionService    |
| Interface       | PascalCase       | TransactionRepository |
| Method          | camelCase        | getTransaction()      |
| Variable        | camelCase        | transactionId         |
| Constant        | UPPER_SNAKE_CASE | MAX_RETRY_COUNT       |
| Enum            | PascalCase       | TransactionStatus     |
| Database table  | snake_case       | transactions          |
| Database column | snake_case       | created_at            |
| API endpoint    | kebab-case       | /api/v1/transactions  |

Không sử dụng:

- Tên biến không có ý nghĩa: a, b, temp, data1.
- Viết tắt không phổ biến.
- Đặt tên biến bằng tiếng Việt không dấu.
- Trộn nhiều quy tắc đặt tên trong cùng một module.

## 1.2. Quy tắc tổ chức code

1. Mỗi class chỉ nên chịu trách nhiệm cho một nhóm nhiệm vụ rõ ràng.
2. Không viết toàn bộ logic nghiệp vụ trong một file.
3. Không viết logic nghiệp vụ trực tiếp trong Controller.
4. Không để API request, database query và business logic trộn lẫn.
5. Ưu tiên tái sử dụng code thay vì copy/paste.
6. Không tạo abstraction/interface nếu chưa có mục đích sử dụng rõ ràng.
7. Không tạo file hoặc module chỉ để cho đủ cấu trúc.
8. Không commit code debug, secret, credential hoặc dữ liệu giao dịch thật.

## 1.3. Quy tắc quản lý bộ nhớ và tài nguyên

Tất cả thành viên phải chú ý:

- Không giữ dữ liệu lớn trong RAM nếu có thể xử lý theo từng batch.
- Không tạo object hoặc collection không cần thiết.
- Không lưu dữ liệu giao dịch lâu dài trong cache không có giới hạn.
- Phải giải phóng tài nguyên như stream, file handle, database connection.
- Không tạo thread/task vô hạn.
- Không sử dụng vòng lặp hoặc truy vấn có khả năng làm tăng bộ nhớ không kiểm soát.
- Không tải toàn bộ dữ liệu database lên bộ nhớ chỉ để lọc hoặc phân trang.
- Không lưu thông tin nhạy cảm trong log hoặc cache.

Mọi service phải có giới hạn tài nguyên và cơ chế giám sát.

---