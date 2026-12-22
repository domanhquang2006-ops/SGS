# SGS-16 · Bản tích hợp cho 5 thành viên

## Mục đích

Mỗi máy chạy một bản Odoo 19 và PostgreSQL 16 độc lập. Cùng phiên bản mã và bộ dữ liệu mẫu.
Chỉ phần hiểu câu lệnh được mô phỏng. Tồn kho được đọc từ Odoo. Nút xác nhận tạo phiếu nháp
thật trên DB thử. Chỉ dùng dự án Compose riêng `sgs-team`, không dùng DB thật.

## Lấy đúng phiên bản tích hợp

Mỗi người dùng Git và Docker Desktop ở chế độ Linux trên máy riêng. Chạy lệnh PowerShell
trong một thư mục cha còn trống tên `SGS-team`. Nếu đã có bản sao SGS chứa công việc dở,
giữ nguyên thư mục cũ. Lệnh dưới đây lấy cả phần SGS-16 và cấu hình nhóm dù chưa vào `main`.

```powershell
git clone --branch feature/sgs-team-integration https://github.com/domanhquang2006-ops/SGS.git SGS-team
Set-Location SGS-team
git status -sb
git rev-parse --short HEAD
docker version
docker compose version
```

Nếu đã có bản sao sạch và đang đứng trong repo đó, dùng nhóm lệnh sau thay cho clone.
Kiểm tra `git status --short` trống trước khi chuyển nhánh. Dừng nếu có thay đổi chưa lưu.

```powershell
git status --short
git fetch origin
git switch feature/sgs-team-integration
git pull --ff-only origin feature/sgs-team-integration
git rev-parse --short HEAD
```

Đối chiếu mã commit giữa 5 máy trước buổi thử. Nếu Git báo không thể cập nhật thẳng
(`fast-forward`), giữ nguyên lịch sử và trao đổi với người phụ trách tích hợp.

## Khởi động trên Windows

Cần hai image `odoo:19.0` và `postgres:16`. Docker Compose có thể tải chúng trong lần đầu.
Chạy từ thư mục chứa cả hai tệp Compose. Mỗi máy có thể dùng cùng cổng 18080.
Không tạo lại DB hoặc thay mật khẩu của môi trường đã chạy.

1. Nếu chưa có tệp cấu hình, sao chép mẫu bằng lệnh bên dưới. Tự đặt hai mật khẩu dài, riêng biệt
   cho `POSTGRES_PASSWORD` và `ODOO_ADMIN_PASSWD`. Mật khẩu quản trị DB Odoo chỉ dùng chữ Latin,
   số, dấu gạch dưới hoặc gạch ngang. Giữ `POSTGRES_HOST=db`, `POSTGRES_PORT=5432`.
   Để trống khóa AI. Không gửi cấu hình riêng lên Git hoặc nhóm chat.
2. Kiểm tra cổng 18080 còn trống, đổi biến cổng nếu cần. Dùng cùng cửa sổ PowerShell cho các lệnh.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
# Đặt mật khẩu trước khi tiếp tục.
$env:ODOO_PORT = "18080"
$team = @("-p", "sgs-team", "-f", "docker-compose.yml", "-f", "docker-compose.team.yml")
docker compose @team config --quiet
docker compose @team up -d --wait
docker compose @team ps
```

3. Mở http://127.0.0.1:18080/web/database/manager và tạo DB mới `sgs_team_demo` với dữ liệu
   demo, email đăng nhập và mật khẩu quản trị Odoo riêng. Dùng `ODOO_ADMIN_PASSWD` cho Master
   Password. Trong Ứng dụng tìm `sgs`, kích hoạt SGS. Nếu đã có DB đúng phiên bản, bỏ qua tạo mới.
4. Trong Cài đặt → Người dùng, đặt mật khẩu riêng cho tài khoản demo khi cần. Kiểm tra
   `sgs_demo_staff_a` chỉ có WH-A, `sgs_demo_staff_b` chỉ có WH-B và `sgs_demo_manager_a`
   có quyền duyệt cùng hai kho. Không cấp quyền quản trị cho tài khoản kho.
5. Mở SGS → Tổng quan. Mở Trợ lý SGS và chọn “Chuyển sang mô phỏng” trước tin nhắn đầu tiên.
   Lệnh mô phỏng dùng mã kho WHA và WHB. Tiêu đề “Mô phỏng · Dữ liệu Odoo” cho biết lệnh chạy trong Odoo, không gửi tới nhà cung cấp AI. Kết quả tra cứu có nhãn [Demo].

| Người thử | Thao tác | Kết quả mong đợi trên dữ liệu mới |
|---|---|---|
| Kiệt | Khởi động rồi mở Dashboard | Web và DB khỏe, chọn được kho theo quyền |
| Khánh | Dùng quản lý gửi `Tồn SKU-STD-01 WHA` | 20 thực tế, 5 đã giữ, 15 chưa giữ |
| Giang Anh | Gửi câu ngoài cú pháp và lệnh tra tồn | Có hướng dẫn mẫu, không gọi nhà cung cấp |
| Quang | Dùng quản lý gửi `Chuyển SKU-STD-01 3 WHA WHB` | Chờ xác nhận, xác nhận lặp chỉ một phiếu nháp |
| Nhã | Dùng nhân viên A hỏi WHB, quản lý hủy đề xuất mới | Không lộ tồn kho B, không tạo thêm phiếu |

## Phát triển trên nhánh riêng

Từ thư mục repo đã lấy ở trên, kiểm tra trạng thái sạch. Ví dụ dưới dùng một nhánh
cho giao diện. Thay tên bằng tên phù hợp với công việc, mỗi người dùng một nhánh riêng.

```powershell
git fetch origin
git switch --no-track -c feature/sgs-20-chat-ui origin/feature/sgs-team-integration
```

| Thành viên | Nhánh ví dụ | Phạm vi chính trong `odoo_addons/sgs/` |
|---|---|---|
| Quang | `feature/sgs-18-transfer-checks` | `models/transfer_proposal.py`, `services/transfer_service.py`, quyền kho và tích hợp |
| Kiệt | `feature/sgs-20-chat-ui` | `static/src/chat/`, `static/src/dashboard/`, thành phần OWL |
| Khánh | `feature/sgs-21-chat-routes` | `controllers/`, dữ liệu mẫu và kiểm tra đầu vào API |
| Giang Anh | `feature/sgs-16-provider-tests` | `services/ai/`, `services/ai_adapter.py`, kiểm thử nhà cung cấp giả lập |
| Nhã | `feature/sgs-22-qa` | `tests/`, `static/tests/`, kiểm thử hồi quy theo quyền |

### Kết nối một tính năng

1. Thống nhất khóa, đường dẫn, kiểu đọc hoặc ghi và cấu trúc dữ liệu trước khi cùng lập trình.
   Ví dụ đã có trong [chat_features.js](../odoo_addons/sgs/static/src/chat/chat_features.js)
   là `chat.send` → `/sgs/chat/send` → `write` → `chatSend`.
2. Giao diện đăng ký một lần bằng `registerFeature`, gọi qua `sgs.call(key, payload)`.
   Tái sử dụng kiểm tra đầu vào và đầu ra trong [contracts.js](../odoo_addons/sgs/static/src/core/contracts.js).
   Khi thêm JS hoặc XML mới, kiểm tra đường dẫn trong `__manifest__.py`.
3. Controller dùng `request.env` và gọi dịch vụ nghiệp vụ. Dịch vụ kiểm tra người dùng,
   công ty và quyền kho. Thêm import khi tạo module Python. Phối hợp trước khi sửa tệp dùng chung.
4. Việc đăng ký giao diện không cấp quyền cho AI. Chỉ ba công cụ hiện có được phép.
   Xác nhận, hủy và xem trạng thái đề xuất tiếp tục do người dùng thao tác.
5. Kiểm tra trường hợp hợp lệ, sai dữ liệu và từ chối truy cập. Với thay đổi Python, khởi động
   lại web. Với model, XML, quyền, manifest hoặc tài nguyên mới, chạy quy trình nâng cấp bên dưới.
   Sau đó tải lại trình duyệt và chạy lại hàng tương ứng trong bảng kiểm thử.

### Gửi thay đổi

Ví dụ sau dành cho Kiệt khi đã sửa đúng tệp minh họa. Thay đường dẫn và thông điệp theo
công việc thực tế. Chỉ đưa vào commit các tệp đã kiểm tra.

```powershell
git status --short
git diff --check
git add -- odoo_addons/sgs/static/src/chat/chat_panel.xml
git diff --cached --check
git diff --cached
git commit -m "feat(sgs): improve chat panel layout (SGS-20)"
git push -u origin HEAD
```

Trên GitHub chọn **New pull request**, đặt **base** là `feature/sgs-team-integration`,
**compare** là nhánh cá nhân và chọn **Create draft pull request**. Ghi rõ thay đổi, cách thử
và kết quả. Không đẩy trực tiếp vào nhánh chung hoặc tự gộp PR. Quy trình này áp dụng
khi nhánh tích hợp còn là nhánh đích của nhóm.

## Cập nhật và dừng

Chỉ chạy nâng cấp sau khi đã có DB thử và sao lưu dữ liệu cần giữ. Đặt lại biến `$team`
và `$env:ODOO_PORT` nếu mở cửa sổ mới.

```powershell
docker compose @team stop web
docker compose @team run --rm web odoo -d sgs_team_demo -u sgs --stop-after-init --no-http
docker compose @team up -d --wait web
# Chỉ chạy khi kết thúc buổi thử
docker compose @team stop
```

Lệnh cuối dùng khi kết thúc buổi thử. Giữ cả hai volume. Ghi nhận phiên bản mã, hệ điều hành,
kết quả từng bước và lỗi đã che dữ liệu nhạy cảm. Không mở cổng PostgreSQL, không chia sẻ mật khẩu.
