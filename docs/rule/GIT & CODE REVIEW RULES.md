# GIT & CODE REVIEW RULES

1. Không commit API key, password, token hoặc private key.
2. Sử dụng environment variables hoặc secret manager.
3. Không log số tài khoản, thông tin định danh hoặc dữ liệu giao dịch nhạy cảm đầy đủ.
4. Có cơ chế phân quyền theo role.
5. Validate mọi dữ liệu đầu vào.
6. Sử dụng parameterized queries.
7. Không tin tưởng dữ liệu đến từ AI.
8. Không cho phép AI tự ý sửa dữ liệu giao dịch gốc.
9. Có audit log cho thao tác nghiệp vụ quan trọng.
10. Phân quyền truy cập database theo service.
11. Mã hóa dữ liệu nhạy cảm theo yêu cầu bảo mật.
12. Không đưa dữ liệu ngân hàng thật lên các AI API bên ngoài khi chưa có phê duyệt về bảo mật và dữ liệu.


## 7.1. Branch naming

```text
main
develop
feature/<member>/<task-id>-<description>
bugfix/<member>/<task-id>-<description>
hotfix/<description>
```

Ví dụ:

```text
feature/giang/BE-001-transaction-service
feature/nam/FE-002-transaction-dashboard
feature/hoa/AI-001-reconciliation-model
```

## 7.2. Commit convention

```text
feat: add transaction reconciliation API
fix: correct transaction matching logic
refactor: improve transaction service
test: add reconciliation unit tests
docs: update API documentation
chore: update dependencies
```

## 7.3. Pull Request rules

- Không push trực tiếp lên main.
- Không merge khi chưa review.
- Không merge khi CI thất bại.
- Phải có mô tả thay đổi.
- Phải có test phù hợp.
- Không merge code có secret hoặc dữ liệu nhạy cảm.
- Mỗi PR nên tập trung vào một nhiệm vụ.
- Người viết PR không tự approve PR của mình.

---