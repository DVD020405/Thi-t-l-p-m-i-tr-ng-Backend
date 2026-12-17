# Security review — DEV Foundation (2026-12-17)

- Input là ZIP của repository, chứa .git và .idea. Artifact bỏ cả hai, không
  chứa .env thực, runtime credentials, build cache, database dumps hoặc dữ liệu
  ngân hàng. .env.example là template, script sinh mật khẩu local ngẫu nhiên.
- Gitleaks 8.30.1 dir --redact trên snapshot ban đầu: 1 finding ở
  docs/api/README.md (curl mock Authorization header, token được mô tả là synthetic).
  Đã đổi ví dụ sang token sinh runtime, không hardcode.
- Gitleaks 8.30.1 git --redact --log-opts=--all trên Git gốc: **22 findings /
  170 commits** (17 generic-api-key và 5 curl-auth-header). Nằm trong test/
  idempotency, audit masking, QA smoke script, DEV API docs. Có dấu hiệu fixture/mock,
  **chưa có independent maintainer xác nhận tất cả**. Không đưa giá trị phát hiện vào
  tài liệu. Không commit/rewrite history, không rotate credential thay maintainer.
- CI gate: scan toàn cây tracked ở HEAD + các commit mới trong PR/push range.
  Không tạo allowlist/baseline che cảnh báo mới. Full history scan riêng cần
  maintainer phân loại, revoke/rotate nếu là credential thật và xử lý lịch sử
  cùng team. Không claim lịch sử sạch cho đến khi xác nhận.
- Chạy lại history scan trên repo gốc (Git Bash):
  docker run --rm --network none -v "$(pwd):/repo:ro" -w /repo ghcr.io/gitleaks/gitleaks:v8.30.1 git --redact --log-opts="--all".
- Review security status: **PENDING maintainer review**. Không merge nếu còn
  credential thật hoặc chưa đáp ứng policy của team; không claim G1 Approval.
