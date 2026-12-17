# BACKEND CODING RULES

## 3.1. Technology

- Java
- Spring Boot (nếu được thống nhất làm framework)
- REST API
- PostgreSQL
- JPA/Hibernate hoặc JDBC theo nhu cầu nghiệp vụ
- Maven hoặc Gradle (chọn một công cụ thống nhất)

## 3.2. Microservice architecture

Mỗi microservice phải có trách nhiệm nghiệp vụ riêng.

Các service dự kiến:

| Service                | Responsibility                      |
| ---------------------- | ----------------------------------- |
| API Gateway            | Routing, authentication entry point |
| Auth Service           | Authentication, authorization       |
| Transaction Service    | Quản lý giao dịch                   |
| Reconciliation Service | Xử lý đối soát                      |
| Exception Service      | Quản lý giao dịch ngoại lệ          |
| Workflow Service       | Điều phối quy trình xử lý           |
| Notification Service   | Thông báo                           |

Danh sách trên là phân chia kiến trúc đề xuất, cần xác nhận theo nghiệp vụ cuối cùng.

## 3.3. Folder structure

```text
transaction-service/
├── src/main/java/com/aibank/transaction/
│   ├── controller/
│   ├── service/
│   │   └── impl/
│   ├── repository/
│   ├── entity/
│   ├── dto/
│   │   ├── request/
│   │   └── response/
│   ├── mapper/
│   ├── exception/
│   ├── config/
│   ├── validation/
│   └── TransactionApplication.java
│
├── src/main/resources/
│   ├── application.yml
│   └── db/migration/
│
└── src/test/
```

## 3.4. Layer rules

**Controller**

- Nhận request.
- Validate dữ liệu đầu vào ở mức phù hợp.
- Gọi Service.
- Trả response.
- Không chứa business logic.

**Service**

- Xử lý business logic.
- Quản lý transaction boundary.
- Điều phối repository và các dependency.
- Không trực tiếp phụ thuộc vào HTTP request/response.

**Repository**

- Truy vấn database.
- Không chứa business logic.
- Không trả dữ liệu không cần thiết.

**DTO**

- Phân tách request và response.
- Không expose trực tiếp Entity ra API.
- Không trả thông tin nội bộ database.

**Mapper**

- Chuyển đổi Entity và DTO.
- Không chứa business logic.

## 3.5. API rules

- Sử dụng RESTful API.
- Version API: `/api/v1/...`
- Sử dụng HTTP status code phù hợp.
- Response phải thống nhất format.
- Có pagination, sorting và filtering.
- Có validation request.
- Có global exception handler.
- Có API documentation.
- Không expose internal service endpoint ra public.

Response mẫu:

```json
{
  "success": true,
  "message": "Transaction retrieved successfully",
  "data": {},
  "timestamp": "2026-11-15T10:00:00Z"
}
```

## 3.6. Microservice communication

- Ưu tiên giao tiếp thông qua API contract rõ ràng.
- Không truy cập trực tiếp database của service khác.
- Không tạo vòng phụ thuộc giữa các service.
- Có timeout cho HTTP client.
- Có retry có giới hạn và exponential backoff khi phù hợp.
- Không retry các thao tác không idempotent nếu chưa có cơ chế bảo vệ.
- Sử dụng correlation ID để trace request.
- Với xử lý bất đồng bộ, phải có cơ chế retry và dead-letter handling.
- Cân nhắc transactional outbox khi cần đảm bảo nhất quán giữa database và message broker.

## 3.7. Java memory management

- Không tạo thread thủ công nếu không thực sự cần thiết.
- Không sử dụng static collection để giữ dữ liệu nghiệp vụ.
- Không load toàn bộ bảng database vào List.
- Sử dụng pagination và streaming phù hợp.
- Cấu hình connection pool.
- Cấu hình giới hạn thread pool.
- Không giữ Entity hoặc Hibernate Session lâu hơn cần thiết.
- Tránh N+1 query.
- Theo dõi heap usage và garbage collection.
- Không tăng JVM heap tùy tiện để xử lý memory leak.

---