# DEV Foundation — hướng dẫn Windows / PowerShell

Scope: local DEV / CI on synthetic data. Không phải UAT/production/bank environment.
Không start Camunda, Keycloak, MinIO theo mặc định; integration tùy chọn giữ nguyên.

## 1. Chuẩn bị và ứng dụng vào repository
1. Sao lưu các thay đổi chưa commit, làm việc trên feature branch của repo gốc.
2. Kiểm tra JDK bằng `java -version` và `$env:JAVA_HOME`. CI dùng Java 21,
   compile target Java 17. Node >=24.15 trong nhánh 24 hoặc Node 26; Python 3.12+.
3. Docker Desktop đã Running (Linux engine); `docker info`, `docker compose version`.
4. Từ repo root, dùng `git status`. Không đưa .git riêng, .idea, node_modules,
   target, .env hoặc evidence runtime chưa kiểm duyệt vào commit.

Nếu đã chạy project DB cũ, đừng xóa volume. Nếu credential cũ khác, khôi phục
file .env cũ và dùng credential local tương ứng; script init không ghi đè.
Nếu chưa có DEV_HTTP_PASSWORD/BACKEND_PORT/FRONTEND_PORT trong .env cũ, bổ sung
port 8080/4200 và tạo password local qua Python:
`python -c "import secrets; print(secrets.token_hex(24))"` (chỉ paste vào editor
của .env, không đưa vào log/screenshot). Không thay mật khẩu DB đang dùng nếu
chưa chủ động thực hiện rotation. Nếu port bận, edit POSTGRES_PORT/BACKEND_PORT/
FRONTEND_PORT của .env (mỗi port khác nhau).

## 2. AC1 — clean clone runtime
Cửa sổ A, repo root:
```powershell
python scripts/dev.py init
python scripts/dev.py db-up
```
DB health check sử dụng app role qua TCP/SELECT 1, không chỉ pg_isready.

Cửa sổ B, repo root:
```powershell
python scripts/dev.py backend
```
Đợi Spring Boot Started. Đây là BE foundation, không trả dữ liệu nghiệp vụ.

Cửa sổ C, repo root:
```powershell
python scripts/dev.py frontend
```
Đợi Angular dev server, mở http://127.0.0.1:4200. Dùng --skip-install khi đã npm ci.

Cửa sổ D, repo root:
```powershell
New-Item -ItemType Directory -Force evidence/dev | Out-Null
python scripts/dev.py check 2>&1 | Tee-Object evidence/dev/ac1-runtime.log
if ($LASTEXITCODE -ne 0) { throw "Runtime smoke failed" }
```
Mong đợi: PostgreSQL app role/Flyway history, health UP, Angular HTML + i18n
assets đều thành công. Chụp riêng Compose ps, /actuator/health và frontend.
Không chụp env, password, token.

## 3. AC2 / AC3 — quality gate
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r scripts/requirements-contract.txt
New-Item -ItemType Directory -Force evidence/dev | Out-Null
.\.venv\Scripts\python.exe scripts/dev.py verify 2>&1 | Tee-Object evidence/dev/ac2-ac3-verify.log
if ($LASTEXITCODE -ne 0) { throw "Quality gate failed" }
```
Verify không thay đổi volume DEV. Migration smoke tạo Compose project random,
PostgreSQL 17 ephemeral (tmpfs) trên host port random, dùng app role; Flyway
chạy cả migration thật (hiện trống) và test-only V999999, kiểm tra row,
history, validate và migrate lần hai bằng 0. Không đưa test DDL vào JAR.
Always teardown project smoke (volume DEV không bị động tới).

Có thể chạy từng phần:
```powershell
Push-Location backend/trer-backend
.\mvnw.cmd -B -ntp verify
Pop-Location
Push-Location frontend
npm ci
npm run lint
npm run format:check
npm run build
npm run test:ci
Pop-Location
.\.venv\Scripts\python.exe scripts/contract_check.py
.\.venv\Scripts\python.exe -m unittest discover -s scripts -p 'test_*.py' -v
python scripts/dev.py migration-smoke
```
Maven verify gồm Checkstyle, context H2, Spring Modulith, package; PostgreSQL
smoke riêng chỉ được enable qua script. Frontend ESLint/tsc/Prettier/Vitest.
Contract 3.1.2 là REVIEW DRAFT, không thực hiện call ngân hàng.

## 4. Swagger / Prism (optional)
```powershell
docker compose -f docs/api/docker-compose.yml up -d
```
http://127.0.0.1:8081 (Swagger UI), http://127.0.0.1:4010 (Prism).
Mock trả synthetic examples, không phải backend, không chứng minh nghiệp vụ.
Nếu 8081/4010 bận, dùng biến API_DOCS_PORT/MOCK_API_PORT trước khi start.

## 5. CI / PR
`.github/workflows/dev-foundation-ci.yml` chạy khi push main/develop/feature/**
hoặc bugfix/**, pull_request và workflow_dispatch. Mỗi bước lỗi fail workflow;
upload evidence always. GitHub Actions tab → DEV Foundation CI → run đúng
commit → Artifacts → dev-foundation-evidence. Kiểm tra đầy đủ mọi bước thành
công, tải artifact, lưu URL run trong PR và bảng AC-EVIDENCE.
Gitleaks scan tracked snapshot và commit range mới với redact; không có quyền admin/secret CI riêng.
Xem SECURITY-REVIEW.md về 22 cảnh báo lịch sử ở ZIP gốc. Nếu scan phát hiện secret, không merge; rotate credential nếu là thật,
xử lý lịch sử Git cùng maintainer. Không tự bỏ rule để làm xanh CI.
Peer/FE/BE/QA review độc lập; không tự approve, không claim bank/G1 approval.

## 6. Dừng và troubleshooting
Ctrl+C ở B và C, sau đó `python scripts/dev.py down` (stop postgres, giữ dữ liệu).
Dừng docs: `docker compose -f docs/api/docker-compose.yml down`.
Không chạy `down -v` trên volume DEV đang dùng. CI fresh runner mới tự xóa volume.

- Docker engine not running: mở Docker Desktop, đợi `docker info` OK.
- Đụng port: đổi local .env, không đổi host ra 0.0.0.0.
- DB unhealthy: kiểm tra role/password khớp volume đã init; không in .env hoặc
  chạy compose config trong báo cáo. Postgres init script chỉ chạy khi volume mới.
- Hạn chế RAM 8 GB: dừng các stack Camunda/ES không cần cho story; không xóa volume.
- Maven tải dependency lỗi: kiểm tra mạng, JDK/cert doanh nghiệp; không tắt TLS.
- Node: phiên bản 24.16 của bạn phù hợp Angular 22; không hạ Angular.
- OpenAPI lỗi: sửa schema/example hợp đồng qua review, không bỏ gate.
- Business APIs không login/mock-auth thật: ngoài story.

Angular scaffold dùng font hệ thống Arial thay cho Google Fonts remote để clean build không phụ thuộc dịch vụ fonts bên ngoài. Angular/Material vẫn giữ nguyên.
