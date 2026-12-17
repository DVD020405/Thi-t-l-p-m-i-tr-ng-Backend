# BANK-AI-15 API Docs — Sprint 1

Swagger UI và Prism Mock API cung cấp tài liệu và dữ liệu synthetic cho hợp đồng
trong [`openapi.yaml`](./openapi.yaml). Mock API không phải backend BANK-AI-15:
nó không xác thực token, ghi dữ liệu, lưu file, chạy workflow hay kết nối hệ thống
ngân hàng. Không gửi dữ liệu hoặc credential thật.

## Chạy local

Cần Docker Desktop/Docker Engine với Docker Compose. Từ thư mục gốc repository:

```powershell
docker compose -f docs/api/docker-compose.yml up -d
docker compose -f docs/api/docker-compose.yml ps
```

Mở:

- Swagger UI: <http://localhost:8081/>
- Prism Mock API: <http://localhost:4010/>

Swagger UI và Mock API dùng chung `openapi.yaml`. Tài nguyên Swagger UI được phục
vụ từ image local; trình duyệt không cần tải giao diện từ CDN. Lần chạy đầu tiên
cần tải các image Docker.

Có thể đổi cổng host nếu bị trùng:

```powershell
$env:API_DOCS_PORT = "8082"
$env:MOCK_API_PORT = "4011"
docker compose -f docs/api/docker-compose.yml up -d
```

Nếu đổi `MOCK_API_PORT`, trong Swagger UI chọn server local và cập nhật biến
`mockPort` tương ứng. Mặc định của hợp đồng là `4010`.

## Dùng thử

Trong Swagger UI, bấm **Authorize** và nhập một chuỗi UUID local (ví dụ tạo bằng phần PowerShell bên dưới) (không nhập
tiền tố `Bearer`). Đây chỉ là chuỗi giả để Prism nhận diện header bắt buộc; Prism
không kiểm tra chữ ký JWT, danh tính hay quyền truy cập.

1. Mở `GET /api/v1/intake/sources`, chọn **Try it out** rồi **Execute**. Prism trả
   ví dụ `syntheticSuccess` đã khai báo trong OpenAPI.
2. Mở `POST /api/v1/intake/batches`, nhập `Idempotency-Key` và dùng JSON example
   có sẵn. Prism mặc định chọn status thành công `200` thấp nhất trong contract;
   response `200` là example mô phỏng và không tạo batch thật. Contract cũng có
   example `201`; có thể yêu cầu riêng qua header Prism `Prefer: code=201`.
3. Có thể yêu cầu error example từ Prism bằng `Prefer`. Ví dụ:

   ```powershell
   $mockToken = [guid]::NewGuid().ToString("N")
   curl.exe -i "http://localhost:4010/api/v1/intake/sources" `
     -H "Authorization: Bearer $mockToken" `
     -H "Prefer: code=403, example=syntheticError"
   ```

   Prism hỗ trợ chọn status/example qua header này. Swagger UI không khai báo
   header `Prefer` (đây là chỉ thị riêng cho mock), vì vậy dùng `curl.exe` để chọn
   error scenario thay vì thêm một tham số ngoài hợp đồng vào API.

## Giới hạn mock

- Mọi response chỉ là example synthetic trong OpenAPI, không đại diện dữ liệu
  thật hoặc trạng thái được lưu giữ; các request POST không tạo tài nguyên bền vững.
- Multipart upload có thể minh họa định dạng request/response, nhưng Prism không
  upload, quét hay lưu file. Swagger UI/mock không chứng minh luồng lưu trữ thật.
- Mock không thực thi nghiệp vụ, phân quyền, kiểm tra JWT hay kết nối Backend.
- Backend Sprint 1 vẫn cần implement các 14 operation trong hợp đồng, bao gồm
  xác thực/phân quyền thật, catalog, đăng ký và quản lý batch, tiếp nhận file,
  submit/validation bất đồng bộ, tra cứu records và audit/events.
- Hợp đồng hiện trạng thái `PROPOSED / NOT BANK-APPROVED`; thay đổi kỹ thuật local
  ở `servers` chỉ khai báo địa chỉ Prism cho demo. Endpoint, request/response
  fields, enum và security scheme không thay đổi.

## Dừng dịch vụ và xử lý sự cố

```powershell
docker compose -f docs/api/docker-compose.yml down
docker compose -f docs/api/docker-compose.yml logs --follow swagger-ui mock-api
docker compose -f docs/api/docker-compose.yml ps
```

- Nếu cổng `8081` hoặc `4010` đang được sử dụng, đặt `API_DOCS_PORT` hoặc
  `MOCK_API_PORT` khác rồi cập nhật server variable `mockPort` trong Swagger UI.
- Nếu service không healthy, kiểm tra Docker Engine đang chạy và xem log; lần
  đầu cần truy cập registry để tải `swaggerapi/swagger-ui:v5` và `stoplight/prism:5`.
- Nếu Swagger UI không tải OpenAPI, xác nhận `docs/api/openapi.yaml` được mount và
  Compose được chạy từ đúng repository.


## Automated contract gate

Từ repository root:

```powershell
python -m pip install -r scripts/requirements-contract.txt
python scripts/contract_check.py
python -m unittest discover -s scripts -p 'test_contract.py' -v
```

Gate kiểm tra OpenAPI 3.1, internal JSON Pointer refs (không tải ref ngoài),
schema, operationId, path params, security declaration, draft review state,
request/response example theo JSON Schema Draft 2020-12 (kể cả UUID/date-time)
và problem status tương ứng HTTP. Multipart example mô tả các part synthetic,
không phải file upload thật. Prism mock không chứng minh implementation.
FE/BE/QA review theo `docs/dev/AC-EVIDENCE.md`; chưa G1 Approval.
