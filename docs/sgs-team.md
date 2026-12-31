# SGS · Bản tích hợp cho 5 thành viên

## Mục đích

Mỗi máy chạy một bản Odoo 19 và PostgreSQL 16 độc lập. Cùng phiên bản mã và bộ dữ liệu mẫu.
Chỉ phần hiểu câu lệnh được mô phỏng. Tồn kho được đọc từ Odoo. Nút xác nhận tạo phiếu nháp
thật trên DB thử. Chỉ dùng dự án Compose riêng `sgs-team`, không dùng DB thật.

## Lấy đúng phiên bản tích hợp

Mỗi người dùng Git và Docker Desktop ở chế độ Linux trên máy riêng. Chạy lệnh PowerShell
trong một thư mục cha còn trống tên `SGS-team`. Nếu đã có bản sao SGS chứa công việc dở,
giữ nguyên thư mục cũ. Lệnh dưới đây lấy cả phần SGS-16 và cấu hình nhóm dù chưa vào `main`.

```powershell
git clone --branch staging https://github.com/domanhquang2006-ops/SGS.git SGS-team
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
git switch staging
git pull --ff-only origin staging
git rev-parse --short HEAD
```

Đối chiếu mã commit giữa 5 máy trước buổi thử. Nếu Git báo không thể cập nhật thẳng
(`fast-forward`), giữ nguyên lịch sử và trao đổi với người phụ trách tích hợp.

`staging` là nhánh Git tích hợp. Mỗi máy dùng riêng DB và kho tệp. Việc GitHub nhập PR
không tự cập nhật container trên máy. Khi đổi thư mục clone, kiểm tra lại đường dẫn
đang gắn vào `/mnt/extra-addons` trước khi nâng cấp. Không chạy hai dự án cùng tên
`sgs-team` trên một Docker Engine nếu cần hai bộ dữ liệu độc lập.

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

Hai mẫu câu ở bảng dưới dùng mã liền, mỗi phần cách nhau một dấu cách. Với số thập phân, bộ mô phỏng nhận dấu chấm hoặc dấu phẩy, sau đó Odoo kiểm tra độ chính xác theo đơn vị. Câu khác mẫu sẽ nhận hướng dẫn cú pháp. Thử trên DB riêng vì nút xác nhận tạo dữ liệu thật trong DB này.

Không chạy `scripts/poc03_ai_tool_calling.py` để dựng bản nhóm. Đây là phép thử riêng có chế độ mặc định `live`, có thể gửi yêu cầu ra ngoài. Bản Compose nhóm diễn giải lệnh bằng [demo.py](../odoo_addons/sgs/services/ai/demo.py).

| Người thử | Thao tác | Kết quả mong đợi trên dữ liệu mới |
|---|---|---|
| Kiệt | Khởi động rồi mở Dashboard | Web và DB khỏe, chọn được kho theo quyền |
| Khánh | Dùng quản lý gửi `Tồn SKU-STD-01 WHA` | 20 thực tế, 5 đã giữ, 15 chưa giữ |
| Giang Anh | Gửi câu ngoài cú pháp và lệnh tra tồn | Có hướng dẫn mẫu, không gọi nhà cung cấp |
| Quang | Dùng quản lý gửi `Chuyển SKU-STD-01 3 WHA WHB` | Chờ xác nhận, xác nhận lặp chỉ một phiếu nháp |
| Nhã | Dùng nhân viên A hỏi WHB, quản lý hủy đề xuất mới | Không lộ tồn kho B, không tạo thêm phiếu |

## Kiểm tra đa kho sau khi nâng cấp SGS-23

Trong công ty chính, kiểm tra Kho → Cấu hình → Kho hàng. Ba kho phân phối là
`WH-CENTRAL` (WHC), `WH-HN` (WHHN) và `WH-HCM` (WHHCM). Odoo tạo tuyến
từ WHC qua vị trí Transit của công ty đến từng kho vùng. Kho có sẵn vẫn dùng được.
Khi nâng cấp, SGS bổ sung quyền đa vị trí và tuyến nhiều bước cho nhóm người dùng Kho.
Quản trị viên chọn **Allowed Warehouses** theo từng người để cấp quyền tra cứu trong SGS.

Trên DB thử, mở sản phẩm theo dõi tồn, chọn **Replenish**, chọn kho vùng và tuyến
cung ứng từ WHC. Mở phiếu xuất tại WHC trước, sau đó nhận tại kho vùng.
Đối chiếu tồn ở từng chặng theo [TC-SGS-023b](tester.md).
Lệnh chuyển trực tiếp trong Chat vẫn tạo một phiếu nội bộ nháp sau khi duyệt.
Khi nhân viên xác nhận phiếu này trong Kho, phiếu chờ tới khi giữ đủ hàng.

## Dữ liệu B2B cho SGS-31

Từ thư mục repo, dùng Docker Compose và tệp `.env` đã chuẩn bị ở trên.
Script dùng project riêng `sgs31-demo`, DB `sgs31_b2b` và dịch vụ PostgreSQL
`db` của project đó. **Reset xóa và tạo lại DB này cùng filestore của nó.**
Chỉ dùng reset khi muốn bỏ toàn bộ giao dịch thử trước đó.

```powershell
python scripts/demo_b2b.py reset --confirm-reset
```

Nhập mật khẩu mới cho tài khoản Odoo `admin` khi được hỏi. Khi tự động hóa,
truyền mật khẩu qua biến môi trường `SGS_DEMO_PASSWORD` của tiến trình.
Script khởi tạo công ty Việt Nam, cài `l10n_vn` và `sgs`, rồi nạp các tệp
demo của SGS trong một giao dịch. Dữ liệu B2B, gồm bảng giá và hai đơn mua,
chỉ nạp khi công ty của WH-CENTRAL dùng VND. Khi cài hoặc nâng cấp trên DB
demo dùng USD hay tiền tệ khác, SGS bỏ qua việc tạo dữ liệu B2B mới.
Các chứng từ đã có từ bản demo trước được giữ nguyên.

Demo mới dùng hai nhóm hàng FIFO và AVCO do SGS-29 cấu hình. Khi nâng cấp,
Odoo giữ nguyên dữ liệu và nhóm hàng của sản phẩm demo đã có.

Để mở giao diện ở [localhost:18082](http://127.0.0.1:18082/web?db=sgs31_b2b),
chạy trong PowerShell từ thư mục repo:

```powershell
$b2b = @("-p", "sgs31-demo", "-f", "docker-compose.yml", "-f", "docker-compose.team.yml")
$env:ODOO_PORT = "18082"
docker compose @b2b up -d --wait web
```

Nếu cổng mặc định đang được dùng, đặt `$env:ODOO_PORT = "18088"` trước khi
chạy lệnh trên và mở Odoo ở cổng đã chọn. Script dùng cùng biến môi trường.
Reset khởi động lại web nếu dịch vụ đã chạy trước đó. Với DB mới, chạy lệnh
Compose ở trên để mở giao diện sau khi reset.

Khi cập nhật code, dùng `upgrade` để chạy `-u sgs` và in số dư hiện tại.
Script tạm dừng rồi khởi động lại dịch vụ web của demo nếu đang chạy.
Lệnh `check` đọc lại hai phiếu nhập và tồn từng kho. Sau khi dùng xong,
dừng riêng môi trường này bằng `docker compose @b2b stop`.

```powershell
python scripts/demo_b2b.py upgrade
python scripts/demo_b2b.py check
```

| SKU | WH-CENTRAL | WH-HN | WH-HCM | Transit |
| --- | ---: | ---: | ---: | ---: |
| SKU-FIFO-01 | 12 | 5 | 3 | 0 |
| SKU-AVCO-01 | 12 | 5 | 3 | 0 |

Mỗi NCC cung cấp 10 đơn vị mỗi SKU. Đơn `SGS-B2B-A` của An Phú có giá
100.000 đồng/đơn vị, thời gian giao 3 ngày. Đơn `SGS-B2B-B` của Bình Minh
có giá 120.000 đồng/đơn vị, thời gian giao 2 ngày. Hai khách hàng để thử
đơn bán là Siêu thị Phố Xanh và TMĐT Chợ Mây. Xem [các ca QA](tester.md#sgs-31).

## Phát triển trên nhánh riêng

Trước khi tạo nhánh phải có issue, theo mục 5.1 trong [AGENTS.md](../AGENTS.md). Tên nhánh là
`issue-<số>-<tên-ngắn>`. Từ thư mục repo đã lấy ở trên, kiểm tra trạng thái sạch. Số 120 dưới
đây chỉ là ví dụ, thay bằng số issue của công việc. Mỗi người dùng một nhánh riêng.

```powershell
git fetch origin
git switch --no-track -c issue-120-chat-ui origin/staging
```

| Thành viên | Nhánh ví dụ | Phạm vi chính trong `odoo_addons/sgs/` |
|---|---|---|
| Quang | `issue-<số>-transfer-checks` | `models/transfer_proposal.py`, `services/transfer_service.py`, quyền kho và tích hợp |
| Kiệt | `issue-<số>-chat-ui` | `static/src/chat/`, `static/src/dashboard/`, thành phần OWL |
| Khánh | `issue-<số>-chat-routes` | `controllers/`, dữ liệu mẫu và kiểm tra đầu vào API |
| Giang Anh | `issue-<số>-provider-errors` | `services/ai/`, `services/ai_adapter.py`, kiểm thử nhà cung cấp giả lập |
| Nhã | `issue-<số>-qa` | `tests/`, `static/tests/`, kiểm thử hồi quy theo quyền |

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

Trên GitHub chọn **New pull request**, đặt **base** là `staging`,
**compare** là nhánh cá nhân và chọn **Create draft pull request**. Ghi `Closes #<số>`, thay đổi, cách thử
và kết quả. Khi đủ điều kiện, chuyển từ **Draft** sang **Ready for review** để sẵn sàng duyệt. Không đẩy trực tiếp vào nhánh chung. Quy trình này áp dụng
cho cả thay đổi mã, tài liệu và kiểm thử.

## Khi nào được ghép mã?

Ngày 22/12/2026, `staging` là nhánh mặc định. Cả hai nhánh yêu cầu PR cập nhật với nhánh đích và `sgs-ci` từ GitHub Actions đạt. Các quy tắc áp dụng cả quản trị viên, cấm ép đẩy và xóa nhánh. Trên `staging`, người có quyền ghi có thể nhập PR khi đủ điều kiện mà không bắt buộc một người duyệt. Trên `main`, mã mới làm mất hiệu lực lần duyệt trước.

```mermaid
flowchart LR
    J[Task Jira] --> I[Dev tạo issue]
    I --> F[Nhánh issue từ origin/staging]
    F --> P[PR vào staging kèm issue QA test]
    P --> T{sgs-ci đạt?}
    T -->|Chưa| F
    T -->|Có| M[Nhóm kiểm tra và nhập staging]
    M --> Q[CI sau merge và tester kiểm tra]
    Q -->|Có lỗi| B[Sub-issue cho dev sửa]
    B --> F
    Q -->|Đạt| N[Kéo Jira sang Done và báo Quang]
    N --> R[Quang kiểm tra lại và mở PR vào main]
    R --> A[CI trên bản cập nhật và thành viên khác duyệt]
    A --> G[main]
```

1. Trước khi nhập PR, kiểm tra đúng nhánh đích và phần **Files changed**. Nếu có xung đột, giữ đủ đăng ký tính năng và bài kiểm thử của cả hai phía. Đẩy lại nhánh cá nhân, chờ kết quả trên phiên bản mới.
2. Mở **Checks → sgs-ci**. Đọc số bài cài mới, bản nền, nâng cấp, nâng cấp lại, ba dòng `POC-02` và dòng `HOOT @sgs`. Không coi lượt bị bỏ qua hoặc kết quả CodeRabbit là bằng chứng CI đã đạt.
3. Sau khi nhập vào `staging`, kiểm tra lượt chạy theo sự kiện `push` và cập nhật bản thử. Dev ghi commit và nơi test vào issue `[QA Test]` đã tạo để tester kiểm tra. Không chờ tester trước khi nhập vào `staging`. Không tự mở PR vào `main`: báo Quang để kiểm tra lại và quyết định. Trên `main` cần ít nhất một người duyệt, nhánh cập nhật và `sgs-ci` đạt. Khi đẩy mã mới, kiểm tra lại yêu cầu duyệt.
4. Nếu cần hoàn tác, xác định commit tốt gần nhất, chuẩn bị PR hoàn tác và thử lại trên DB riêng. Với thay đổi dữ liệu, dừng ghi rồi kiểm tra khôi phục đồng bộ mã, PostgreSQL và kho tệp trước khi cho phép sử dụng.

## Cập nhật và dừng

Chỉ chạy nâng cấp sau khi đã có DB thử và sao lưu dữ liệu cần giữ. Đặt lại biến `$team`
và `$env:ODOO_PORT` nếu mở cửa sổ mới. Lưu bản sao PostgreSQL và filestore cùng thời điểm khi web đã dừng. Nếu lệnh nâng cấp thất bại, giữ web dừng và xem nhật ký trước khi quyết định khôi phục.

```powershell
docker compose @team stop web
if ($LASTEXITCODE) { throw "Chưa dừng được Odoo" }
# Xác nhận đã có bản sao dữ liệu và kho tệp trước khi chạy lệnh tiếp.
docker compose @team run --rm web odoo -d sgs_team_demo -u sgs --stop-after-init --no-http
if ($LASTEXITCODE) { throw "Nâng cấp thất bại. Giữ web dừng." }
docker compose @team up -d --wait web
docker compose @team ps
```

Kết thúc buổi thử bằng `docker compose @team stop`. Giữ cả hai volume. Ghi nhận phiên bản mã, hệ điều hành,
kết quả từng bước và lỗi đã che dữ liệu nhạy cảm. Không mở cổng PostgreSQL, không chia sẻ mật khẩu.
