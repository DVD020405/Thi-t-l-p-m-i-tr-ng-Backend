# BANK-AI-15 — Transaction Reconciliation Exception Resolver

## Khởi động DEV nhanh (Windows / PowerShell)

**Môi trường local synthetic, không phải môi trường ngân hàng.** Contract vẫn là
review draft; không claim G1 Approval. Chỉ PostgreSQL là bắt buộc cho foundation
DEV, Camunda/Keycloak/MinIO là các integration tùy chọn. Không đổi framework.

Chuẩn bị JDK 17+ (CI dùng 21), Node 24.15+ hoặc 26, npm, Python 3.12+,
Docker Desktop (Linux containers, Compose v2 có `--wait`). Kiểm tra:

```powershell
java -version
node -v
npm -v
python --version
docker compose version
```

Từ repo root chạy:

```powershell
python scripts/dev.py init
python scripts/dev.py db-up
```

Mở thêm hai cửa sổ PowerShell tại repo root (giữ chúng chạy):

```powershell
# Cửa sổ Backend
python scripts/dev.py backend
# Cửa sổ Frontend (riêng)
python scripts/dev.py frontend
```

Cửa sổ thứ tư:

```powershell
python scripts/dev.py check
```

- Frontend: http://127.0.0.1:4200/ (scaffold)
- Backend health: http://127.0.0.1:8080/actuator/health (UP)
- DB: PostgreSQL local 5432, app role; các port có thể chỉnh trong `deploy/docker/.env`.
- Không dùng URL/credential ngân hàng. DEV profile bind loopback, tắt Camunda client,
  chỉ expose health; API business chưa triển khai. `init` sinh credential local
  ngẫu nhiên và không ghi đè file đã tồn tại; không commit `.env`.

Chạy quality gate từ repo root:

```powershell
python -m pip install -r scripts/requirements-contract.txt
python scripts/dev.py verify
```

`verify`: Java Checkstyle + Maven verify, npm ci + ESLint/TypeScript +
Prettier + build + test không watch, OpenAPI lint/ref/example + negative tests,
migration smoke trên PostgreSQL riêng (test-only SQL, tự dọn container).
GitHub Actions chạy thêm clean-clone runtime smoke và secret scan. Xem
[DEV Runbook](docs/dev/DEV-RUNBOOK.md) và [AC Evidence / Review](docs/dev/AC-EVIDENCE.md).

Dừng BE/FE bằng Ctrl+C, rồi `python scripts/dev.py down` (không xóa volume).

Các phần cấu hình chi tiết/optional bên dưới vẫn mô tả integration contract
và stack đầy đủ; dùng hướng dẫn DEV nhanh ở trên cho Acceptance Criteria.

## 1. Giới thiệu

BANK-AI-15 là dự án xử lý đối soát giao dịch và điều tra ngoại lệ. Repository hiện
đang ở giai đoạn **project foundation**: đã có backend Spring Boot, cấu hình
infrastructure local, hợp đồng OpenAPI và Angular scaffold. Các API nghiệp vụ,
schema database, quy trình Camunda, tích hợp OIDC hoàn chỉnh, lưu trữ file và AI
**chưa được triển khai**.

OpenAPI Sprint 1 là bản review draft, chưa được ngân hàng phê duyệt. Swagger UI và
Prism mock chỉ phục vụ xem hợp đồng và demo dữ liệu synthetic; chúng không phải
backend nghiệp vụ.

## 2. Kiến trúc đã chốt

- **Modular Monolith:** một ứng dụng Spring Boot, chia theo business feature.
- **Internal layers:** API, Application, Domain, Infrastructure; chỉ tạo layer
  package khi có chức năng thật.
- **Module boundary:** module khác dùng public facade hoặc domain events khi phù
  hợp; không truy cập repository nội bộ.
- **Architecture verification:** Spring Modulith.
- **Persistence:** JPA cho metadata/CRUD và JDBC cho bulk processing.
- **Batch:** Spring Batch cho CSV ingestion; không xử lý từng CSV row bằng Camunda.
- **Workflow:** Camunda 8.9 dành cho Exception Case/Maker-Checker; workflow state
  tách khỏi PostgreSQL nghiệp vụ.
- **File storage:** S3-compatible; abstraction `RawFileStore` là **Planned / Not
  Implemented** cho tới khi có use case và contract lưu trữ.
- Không có business controller, entity, repository, BPMN hoặc migration PDM trong
  foundation hiện tại.

## 3. Technology Stack

| Thành phần | Phiên bản/cấu hình |
|---|---|
| Java | Target Java 17 (`java.version` trong Maven); Spring Boot 4.0.10 yêu cầu Java 17 trở lên |
| Spring Boot | 4.0.10 |
| Maven | Wrapper Maven 3.10.1 |
| Spring Modulith | 2.0.10 |
| Camunda Spring Boot Starter (Spring Boot 4 compatible) | 8.9.29 |
| Spring Data JPA / JDBC / Batch / Security / Flyway | Spring Boot-managed dependencies |
| PostgreSQL | Docker image `postgres:17-alpine` |
| Camunda | 8.9.29; Connectors bundle 8.9.20 |
| MinIO | `RELEASE.2025-04-22T22-12-26Z` |
| Keycloak | 26.6.4, local `start-dev` |
| Angular / Angular CLI | 22.3.0, standalone application |
| Angular Material / CDK | 22.3.0 |
| Transloco | 8.4.0 |
| Node.js / npm tại môi trường scaffold | 26.13.0 / 11.7.0 |

Spring Boot 4.0.x, Spring Modulith 2.0.x và Camunda 8.9 Starter compatibility đã
được đối chiếu với tài liệu chính thức:
[Spring Boot requirements](https://docs.spring.io/spring-boot/4.0/system-requirements.html),
[Spring Modulith compatibility](https://docs.spring.io/spring-modulith/reference/2.0/appendix.html),
[Camunda 8.9 starter](https://docs.camunda.io/docs/8.9/apis-tools/camunda-spring-boot-starter/getting-started/).
Angular 22 hỗ trợ Node 26 theo [Angular version compatibility](https://angular.dev/reference/versions).

**Lưu ý môi trường Java:** máy hiện tại trả Java 8 khi gọi `java -version`, nhưng
Maven báo đang chạy trên JDK 21. Trước khi build/run, đặt `JAVA_HOME` và `PATH`
đến JDK 17 trở lên để tránh dùng nhầm Java runtime.

## 4. Cấu trúc source code hiện tại

Các business module backend có `package-info.java` để khai báo boundary cho
Spring Modulith. Mỗi module đã có các package `api`, `application`, `domain` và
`infrastructure`; chúng hiện chỉ có package marker, chưa có layer implementation
hoặc nghiệp vụ. Từng module và trạng thái:

- `access/`: Access, OIDC và authorization — **Planned / Not Implemented**.
- `sourcecatalog/`: source systems và schema catalog — **Planned / Not Implemented**.
- `intake/`: manifest, batch intake, file ingestion — **Planned / Not Implemented**.
- `reconciliation/`: transaction matching — **Planned / Not Implemented**.
- `exceptioncase/`: exception investigation/case — **Planned / Not Implemented**.
- `resolution/`: resolution rules và approval — **Planned / Not Implemented**.
- `workflow/`: Camunda integration — **Planned / Not Implemented**.
- `audit/`: business audit trail — **Planned / Not Implemented**.
- `shared/`: shared technical components — hiện chưa có implementation.

```text
backend/                                  # Backend application
└── trer-backend/                         # Spring Boot Modular Monolith
    └── src/
        ├── main/
        │   ├── java/trer_backend/
        │   │   ├── TrerBackendApplication.java # Application entry point
        │   │   ├── access/               # Module marker; Planned / Not Implemented
        │   │   ├── sourcecatalog/        # Module marker; Planned / Not Implemented
        │   │   ├── intake/               # Module marker; Planned / Not Implemented
        │   │   ├── reconciliation/       # Module marker; Planned / Not Implemented
        │   │   ├── exceptioncase/        # Module marker; Planned / Not Implemented
        │   │   ├── resolution/           # Module marker; Planned / Not Implemented
        │   │   ├── workflow/             # Module marker; Planned / Not Implemented
        │   │   ├── audit/                # Module marker; Planned / Not Implemented
        │   │   └── shared/               # Module marker; no shared code yet
        │   └── resources/
        │       ├── db/migration/         # Flyway location; no schema migration yet
        │       ├── bpmn/                 # BPMN resources; no process model yet
        │       ├── application.yaml      # Datasource, Batch, JPA, Camunda config
        │       └── application-oidc.yaml # Optional OIDC profile
        └── test/java/trer_backend/       # Context and Modulith boundary tests

frontend/                                 # Angular 22 application
├── src/
│   └── app/
│       ├── core/                        # Planned shared app services
│       ├── features/                    # Planned feature pages/routes
│       ├── shared/                      # Planned reusable UI
│       ├── app.config.ts                # Router, HTTP and Transloco providers
│       └── app.routes.ts                # Empty route list; no business pages
└── public/assets/i18n/                  # Vietnamese and English translation JSON

deploy/                                   # Local infrastructure Compose files
docs/                                     # API contract and engineering rules
tests/                                    # Planned cross-component tests; empty
ai-service/                               # Planned AI module; empty
camunda/                                  # Planned BPMN/process source; empty
tools/                                    # Planned developer tools; empty
```

Các thư mục package con đã được tạo dưới từng business module:

```text
<module>/
├── api/              # REST API; hiện chỉ có package marker
├── application/      # Use cases; hiện chỉ có package marker
├── domain/           # Domain rules; hiện chỉ có package marker
└── infrastructure/   # Persistence/integrations; hiện chỉ có package marker
```

Các package này chưa chứa implementation; domain hiện không phụ thuộc Spring MVC,
JPA hay Camunda vì chưa có domain code.

Frontend hiện là standalone Angular scaffold với `core/`, `features/`, `shared/`,
routing, Angular Material/CDK, Transloco loader và file dịch Việt/Anh. Feature
components, guards, interceptors, API clients, Keycloak login và state management
đều **Planned / Not Implemented**.

## 5. Business modules

Tên module và phạm vi dưới đây phản ánh kiến trúc đã chốt, không khẳng định chức
năng đã hoàn thành:

| Module | Trách nhiệm dự kiến | Trạng thái |
|---|---|---|
| Access | Identity, role/scope authorization | Planned / Not Implemented |
| Source Catalog | Source systems và schema versions | Planned / Not Implemented |
| Intake | Manifest, batches, CSV/file ingestion | Planned / Not Implemented |
| Reconciliation | Matching giao dịch | Planned / Not Implemented |
| Exception Case | Điều tra và quản lý ngoại lệ | Planned / Not Implemented |
| Resolution | Resolution/approval rules | Planned / Not Implemented |
| Workflow | Camunda job workers và User Task integration | Planned / Not Implemented |
| Audit | Audit events | Planned / Not Implemented |
| Shared | Kỹ thuật dùng chung thật sự | Chưa có thành phần dùng chung |

## 6. Cài đặt môi trường phát triển

Prerequisites:

1. JDK 17 trở lên và Maven Wrapper (đã có trong repository).
2. Node.js tương thích Angular 22 (Node 26 được hỗ trợ) và npm.
3. Docker Desktop với Docker Compose cho PostgreSQL, MinIO, Keycloak và Camunda.
4. PowerShell trên Windows cho các lệnh bên dưới.

Chọn JDK trước khi dùng Maven (DEV nhanh ở đầu README):

```powershell
$env:JAVA_HOME = "<duong-dan-toi-JDK-17-hoac-moi-hon>"
$env:Path = "$env:JAVA_HOME\bin;$env:Path"
java -version
```

## 7. Cấu hình `.env` cho integration tùy chọn

Không ghi credential thật vào Git. Nếu chưa có file local, tạo từ template:

```powershell
if (-not (Test-Path "deploy/docker/.env")) {
  Copy-Item "deploy/docker/.env.example" "deploy/docker/.env"
}
```

Mở `deploy/docker/.env` trong editor và cấu hình các giá trị local cần thiết.
Không ghi đè file `.env` đang tồn tại. `.env.example` chỉ là template; OIDC issuer
chưa hoạt động nếu chưa tạo Keycloak realm/client. Biến Camunda client cũng cần
khớp với chế độ auth của Camunda Self-Managed local.

Backend chạy ngoài Compose không tự nạp `deploy/docker/.env`; nhập DB/Camunda
settings vào process environment như hướng dẫn ở mục Backend. Mật khẩu được yêu cầu
bằng prompt ẩn, không ghi vào command history.

## 8. Khởi chạy infrastructure

Lệnh dưới đây dùng các file Compose có sẵn; chưa có Dockerfile backend.

### PostgreSQL

Từ repository root:

```powershell
docker compose --env-file deploy/docker/.env -f deploy/docker/docker-compose.yml up -d
docker compose --env-file deploy/docker/.env -f deploy/docker/docker-compose.yml ps
```

PostgreSQL host port mặc định `5432`; database và role do `.env` cung cấp. Script
init tạo role/grants, **không tạo schema nghiệp vụ**.

### MinIO

```powershell
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.storage.yml up -d
```

URLs theo Compose: API `http://127.0.0.1:9000`, console
`http://127.0.0.1:9001`. Bucket/policy/encryption chưa được khởi tạo; backend
chưa có S3 client hoặc `RawFileStore`.

### Keycloak

```powershell
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.keycloak.yml up -d
```

Console `http://127.0.0.1:8180`; management port mặc định `9002`. Compose chạy
Keycloak local `start-dev`; chưa có realm/client import hoặc OIDC integration
được kiểm thử.

### Camunda 8.9 Self-Managed

```powershell
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.camunda.yml up -d
```

Compose khai báo REST/UI port `8088`, gRPC `26500`, Connectors `8086` và
monitoring `9600`. Camunda lưu runtime data riêng bằng H2; không dùng PostgreSQL
nghiệp vụ. Chưa có BPMN, workers hoặc process nghiệp vụ trong source.

## 9. Chạy Spring Boot Backend với Camunda tùy chọn

Backend yêu cầu PostgreSQL đang chạy và các giá trị app DB role trong `.env`.
Trong PowerShell, nạp URL rồi nhập username/password bằng prompt:

```powershell
$env:DB_URL = "jdbc:postgresql://127.0.0.1:5432/trer_domain"
$env:DB_USERNAME = Read-Host "POSTGRES_APP_USER"
$dbPassword = Read-Host "POSTGRES_APP_PASSWORD" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $dbPassword).Password
$env:CAMUNDA_GRPC_ADDRESS = "http://127.0.0.1:26500"
$env:CAMUNDA_REST_ADDRESS = "http://127.0.0.1:8088"
$env:CAMUNDA_CLIENT_AUTH_METHOD = "basic"
$env:CAMUNDA_CLIENT_AUTH_USERNAME = Read-Host "Camunda client username"
$camundaPassword = Read-Host "Camunda client password" -AsSecureString
$env:CAMUNDA_CLIENT_AUTH_PASSWORD = [System.Net.NetworkCredential]::new("", $camundaPassword).Password
Set-Location backend/trer-backend
.\mvnw.cmd spring-boot:run
```

Flyway đang bật nhưng chưa có migration; không có DDL tạo bảng domain. Hibernate
được đặt `ddl-auto=validate`, không dùng `create`/`update`. Spring Batch tự khởi
động job bị tắt và auto-initialization metadata schema bị tắt; cần schema metadata
được quản lý riêng trước khi có batch job.

Profile OIDC chỉ bật sau khi Keycloak realm đã được cấu hình:

```powershell
$env:SPRING_PROFILES_ACTIVE = "oidc"
$env:OIDC_ISSUER_URI = Read-Host "Keycloak issuer URL"
```

Hiện không có business controller; OpenAPI path không được backend phục vụ. Port
Spring Boot mặc định là `8080` (không override trong project config); Actuator
health path theo convention là `http://localhost:8080/actuator/health`, nhưng quyền
truy cập còn phụ thuộc Spring Security/runtime configuration. DEV profile ở đầu README có kiểm tra health tự động; integration tùy chọn chưa được kiểm thử.

## 10. Chạy Angular Frontend thủ công

```powershell
Set-Location frontend
npm ci
npm start
```

Angular CLI dev server mặc định tại `http://localhost:4200`. Đây là màn hình
foundation, không có API client hay chức năng nghiệp vụ.

## 11. API Documentation và Mock

```powershell
docker compose -f docs/api/docker-compose.yml up -d
```

- Swagger UI: `http://localhost:8081/`
- Prism mock: `http://localhost:4010/`

Prism trả synthetic examples từ [docs/api/openapi.yaml](docs/api/openapi.yaml);
nó không lưu batch/file và không thay thế backend. Contract chưa được phê duyệt.

## 12. Build, test và dừng dịch vụ

Backend (test suite dùng H2 trong memory; test context tắt Flyway và Camunda client,
không kết nối PostgreSQL local):

```powershell
Set-Location backend/trer-backend
.\mvnw.cmd test
.\mvnw.cmd package
```

Architecture verification nằm trong `ModularityTests`. Frontend:

```powershell
Set-Location frontend
npm run build
npm run test:ci
```

Dừng các Compose project (không xóa volumes/dữ liệu):

```powershell
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.camunda.yml down
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.storage.yml down
docker compose --env-file deploy/docker/.env `
  -f deploy/docker/docker-compose.yml `
  -f deploy/docker/docker-compose.keycloak.yml down
docker compose --env-file deploy/docker/.env -f deploy/docker/docker-compose.yml down
docker compose -f docs/api/docker-compose.yml down
```

## 13. Quy tắc tổ chức code

- Business module ở package trực tiếp dưới `trer_backend`.
- Internal code, khi được tạo, nằm theo `api/application/domain/infrastructure`.
- Domain không phụ thuộc Spring MVC, JPA hoặc Camunda.
- Module không gọi repository nội bộ của module khác; chỉ dùng public facade hoặc
  domain events khi use case cần.
- Giữ shared package cho tiện ích kỹ thuật được nhiều module dùng thực tế.
- Spring Modulith test phát hiện dependency vi phạm module/cycle.
- Không tạo entity/repository/controller, migration, BPMN, adapter hoặc interface
  chỉ để lấp đầy thư mục.
- `docs/api/openapi.yaml` là contract draft, không phải implementation.

## 14. Troubleshooting / giới hạn hiện tại

- Nếu Maven báo Java version không phù hợp, kiểm tra `JAVA_HOME` và `PATH`; shell
  hiện tại có thể chọn Java khác với Java Maven đang sử dụng.
- Nếu backend không kết nối được PostgreSQL, kiểm tra Compose health và các biến
  `DB_*`; không có migration nghiệp vụ trong foundation.
- Nếu Keycloak OIDC profile lỗi, cần issuer URI thuộc realm đã tồn tại; repository
  chưa cung cấp realm/client import.
- Nếu Camunda client không xác thực được, đối chiếu client credentials và auth
  method với cấu hình Camunda Self-Managed local; không có worker nghiệp vụ.
- Multipart mock, upload storage, batch persistence và các response OpenAPI đều
  chưa phải xử lý thật.
 
I) Danh sách 30 file tạo mới
 1. Git và CI — 3 file 
  - Danh sách 30 file tạo mới
  - .github/PULL_REQUEST_TEMPLATE.md
  - .github/workflows/dev-foundation-ci.yml
 2. Backend — 4 file
  - backend/trer-backend/config/checkstyle.xml
  - backend/trer-backend/src/main/resources/application-dev.yaml
  - backend/trer-backend/src/test/java/trer_backend/PostgresMigrationSmokeTest.
    java
  - backend/trer-backend/src/test/java/trer_backend/PostgresMigrationSmokeTest.java
 3. Docker — 1 file
   - deploy/docker/docker-compose.smoke.yml
 4. Frontend — 1 file
   - frontend/eslint.config.mjs
 5. Scripts — 5 file
   - scripts/dev.py
   - scripts/contract_check.py
   - scripts/requirements-contract.txt
   - scripts/test_contract.py
   - scripts/test_dev.py
 6. Tài liệu — 3 file
   - docs/dev/DEV-RUNBOOK.md
   - docs/dev/AC-EVIDENCE.md
   - docs/dev/SECURITY-REVIEW.md
 7. Evidence kiểm thử — 13 file
   - docs/dev/evidence-local/AC1-postgresql-role.log
   - docs/dev/evidence-local/AC1-runtime-native.log
   - docs/dev/evidence-local/AC2-backend.log
   - docs/dev/evidence-local/AC2-frontend-build.log
   - docs/dev/evidence-local/AC2-frontend-format.log
   - docs/dev/evidence-local/AC2-frontend-install.log
   - docs/dev/evidence-local/AC2-frontend-lint.log
   - docs/dev/evidence-local/AC2-frontend-tests.log
   - docs/dev/evidence-local/AC2-migration-native.log
   - docs/dev/evidence-local/AC2-source-scan.log
   - docs/dev/evidence-local/AC3-contract-tests.log
   - docs/dev/evidence-local/AC3-openapi.log
   - docs/dev/evidence-local/AC4-history-scan.log
II) 16 file đã chỉnh sửa
 1. Thư mục gốc — 2 file
   - .gitignore
   - README.md
 2. Backend — 3 file
   - backend/trer-backend/mvnw
   - backend/trer-backend/pom.xml
   - backend/trer-backend/src/test/java/trer_backend/TrerBackendApplicationTests.
   java
 3. Docker — 3 file  
   - deploy/docker/.env.example
   - deploy/docker/docker-compose.yml
   - deploy/docker/postgres/init/01-create-app-user.sh
 4. OpenAPI — 2 file
   - docs/api/README.md
   - docs/api/openapi.yaml
 5. Frontend — 6 file
   - frontend/package-lock.json
   - frontend/package.json
   - frontend/src/app/app.spec.ts
   - frontend/src/index.html
   - frontend/src/main.ts
   - frontend/src/styles.scss
   #   T h i - t - l - p - m - i - t r - n g - B a c k e n d  
 