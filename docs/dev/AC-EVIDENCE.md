# AC evidence & Definition of Done — DEV Foundation

Ngày kiểm tra: 17/12/2026. Input: reconciliation-resolver.zip. Scope: synthetic
local DEV, not bank approved. Trạng thái delivery: **READY FOR PR / QA REVIEW —
NOT CLOSED**.

## Acceptance Criteria

| AC | Triển khai | Evidence đã kiểm tra ở sandbox | Trạng thái còn lại |
|---|---|---|---|
| AC1: clean clone DB/BE/FE | README, Python DEV CLI, app-role DB health, local DEV profile | AC1-runtime-native.log: PG 17.12 + packaged backend health UP + Angular HTTP 200 + i18n, Flyway history tồn tại | Native stack PASS; Docker Compose clean clone phải run trên Docker Desktop/GitHub CI |
| AC2: build/lint/test/migration/no secrets | Checkstyle, Maven verify, ESLint/tsc/Prettier/Vitest, disposable migration smoke, Gitleaks CI | AC2-backend.log: 0 violations, 2 passed, 1 smoke skipped by design; AC2-migration-native.log: 1 passed trên PG17, migrate/revalidate/no-op; AC2-frontend-* logs: clean install/lint/format/build, 2 tests pass; AC2-source-scan.log: no detections | CI run chưa có link; Docker smoke chưa chạy; 22 history findings cần maintainer review, xem SECURITY-REVIEW.md |
| AC3: OpenAPI lint/refs/examples/review | OpenAPI spec validator, JSON Schema Draft 2020-12, per-operation lint, refs local, example tests | AC3-openapi.log: 12 paths, 14 operations, 23 schemas, 146 refs, 137 example validations; AC3-contract-tests.log: 6 contract + 4 config tests PASS | FE, BE, QA peer review contract chưa xác nhận |
| AC4: không đổi framework, không mặc định DEV là bank | Java 17 target, Spring Boot 4.0.10, Angular 22.3, Camunda 8.9, PostgreSQL 17 giữ nguyên; default script localhost | Diff + DEV profile; only synthetic sample, no bank endpoint; no bank approval | Reviewer xác nhận scope / local-only, không claim G1 Approval |

Logs trong evidence-local/ là trích xuất từ execution thực, không phải log
giả hoặc kết quả GitHub Actions. Runtime/migration dùng native PostgreSQL vì
sandbox không có Docker; Maven dùng cùng bản 3.10.1 đã tải riêng và JDK 21
do môi trường ban đầu chỉ có JRE. CI dùng Maven Wrapper trên hosted runner.
Không có kết quả peer review hoặc CI green được tự khai báo.

## Review checklist (người review ghi kết quả thật)

| Review role | Review items | Status | Reviewer / link |
|---|---|---|---|
| FE | endpoint, field types/nullability, pagination, multipart, mock examples and errors | PENDING | |
| BE | code/config, auth/scope, idempotency, Flyway location/test-only isolation, contract semantics | PENDING | |
| QA/Tester | clean clone checks, CI artifact/logs, test cases and negative checks, source synthetic | PENDING | |
| Maintainer/security | reviewed 22 Git history detections; credential rotation if actual; verify no real data | PENDING | |
| Peer reviewer | PR diff, independent approval, CI green at HEAD | PENDING | |

## Contract issues requiring review (not changed by this story)
- Source A/B control totals/schema/attestation, role/scope policy, batch PARTIAL
  re-upload/re-submit, audit rules and durable job design remain draft.
- Mock multipart example illustrates part structure; not bank file payload.
- No business implementation or bank approval; no changes to business schema/routes.

## Definition of Done closure
- [x] Source artifact with README/runbook and source-level checks.
- [x] Actual sandbox evidence for each AC, including native runtime/migration.
- [ ] Apply changes to feature branch, push and open PR. PR URL: pending.
- [ ] CI green (all steps on PR HEAD). Actions run URL: pending.
- [ ] Attach actual Actions artifact and Windows clean clone evidence to PR.
- [ ] Independent peer + FE/BE + QA/Tester review. History findings triaged.
- [ ] Only then close task. G1 Approval is **not claimed**.
