# SGS — Hệ thống Quản lý Chuỗi cung ứng (SCM) & Kho vận Thông minh trên Odoo 19 Community & AI

> **Đề tài:** Xây dựng hệ thống quản lý chuỗi cung ứng (SCM) và kho vận thông minh cho doanh nghiệp bán lẻ / thương mại điện tử (mô hình Tổng kho Phân phối cho Siêu thị, Chuỗi bán lẻ & Kênh TMĐT).  
> **Khóa học:** Chuyên đề Python — ITC × AntKing Group (2026)  
> **Bản tích hợp `staging`** — Bảng tồn kho, Chat, đề xuất và xác nhận tạo phiếu nháp đã kết nối trong addon `sgs`. Bản nhóm dùng dữ liệu Odoo và bộ hiểu lệnh mô phỏng.
>
> [Dựng bản nhóm trên máy](docs/sgs-team.md) · [Học luồng nghiệp vụ và API](docs/sgs-integration.md) · [Kiến trúc và cây mã nguồn](docs/architecture.md) · [CI đã chạy](https://github.com/domanhquang2006-ops/SGS/actions/runs/50979489552)

---

## 1. Tổng quan dự án

**SGS** là giải pháp quản lý chuỗi cung ứng và kho vận thông minh đóng gói dưới dạng custom addon (`odoo_addons/sgs`) cài đặt được trên **Odoo 19 Community** (Python 3.x + PostgreSQL), tích hợp **AI Chatbot** (Gemini chính, Grok dự phòng khi được cấu hình) phục vụ mô hình Tổng kho Phân phối B2B:
* **Phase 1 (MVP Lõi — `MVP-01..10`):** Chat tiếng Việt ngay trong Odoo Backend để tra cứu tồn kho (`find_products`, `get_stock_summary`) và đề xuất lập phiếu điều chuyển nội bộ nháp (`prepare_transfer_draft`) với cơ chế xác nhận người dùng, chống gửi trùng, kiểm soát quyền `env.user` và fallback lỗi AI.
* **Phase 2 dự kiến (Mở rộng SCM theo Đề tài):** Mở rộng đầy đủ 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), **Mua hàng (`Purchase`)**, **Phân phối đa kho (`Sales`)**, **Quét mã vạch tương thích Odoo Community (`Barcode`)**, **Định giá tồn kho (`FIFO` / `AVCO`)** và **Tái đặt hàng thông minh 2 tầng (`Reordering Rules`)**.

---

## 2. Công nghệ sử dụng (Baseline Stack)

| Thành phần | Công nghệ / Phiên bản | Ghi chú |
| :--- | :--- | :--- |
| **ERP Platform** | Odoo 19 Community | Custom addon `sgs` (`LGPL-3` core `stock`, không dùng module trả phí Enterprise) |
| **Backend Language** | Python 3.x | Giao tiếp DB hoàn toàn qua Odoo ORM trong ngữ cảnh `env.user` |
| **Database** | PostgreSQL | Quản lý giao dịch ACID |
| **Frontend UI** | Odoo Web Client (XML, QWeb, JavaScript/OWL) | Bảng tồn kho, Chat và thẻ xác nhận. Quét mã vạch thuộc kế hoạch mở rộng |
| **AI Provider** | Gemini chính, Grok dự phòng tùy chọn | Bản nhóm và CI dùng mô phỏng, không cần khóa thật |

---

## 3. Thông tin Nhóm & Phân công Sở hữu (SGSiverTeam)

Nhóm **SGSiverTeam** phân công 5 mảng sở hữu chính theo hướng dẫn Buổi 2 (Slide 3–4) kết hợp quy tắc *Every member remains an AI-first developer* (mỗi thành viên chịu trách nhiệm chính 1 mảng và cùng tham gia phát triển, review, kiểm thử):

| STT | Họ và tên | Email | GitHub | Vai trò & Mảng sở hữu chính (Main) | Mảng phối hợp (Support) | Tài liệu sở hữu chính (D3) |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Lê Duy Khánh** | `khanhdevs19@gmail.com` | `leduykhanhdevs` | **Team Leader & Delivery** · **Business & Product (Main)** | Planning, Demo & Mentor Sync | [project_brief.md](docs/project_brief.md), [project_plan_backlog.md](docs/project_plan_backlog.md), [Báo cáo đề tài gốc PDF](report/H%E1%BB%87%20th%E1%BB%91ng%20SCM%20v%C3%A0%20Kho%20v%E1%BA%ADn%20Th%C3%B4ng%20minh%20tr%C3%AAn%20Odoo%20%26%20AI-1.pdf) |
| 2 | **Đỗ Mạnh Quang** | `domanhquang2006@gmail.com` | `domanhquang2006-ops` | **Architecture (Main)** | Business & Product, Quality & Verification | [architecture.md](docs/architecture.md), [AGENTS.md](AGENTS.md) |
| 3 | **Lê Trí Kiệt** | `kiet.le205thll@gmail.com` | `kietle205thll-bot` | **Odoo Module, Deployment & Release (Main)** | Business & Product (SRS), Architecture | [business_analysis.md](docs/business_analysis.md), [srs.md](docs/srs.md), [README.md](README.md) |
| 4 | **Quỳnh Vương Thanh Nhã** | `tnha4209@gmail.com` | `tnha4209-cmyk` | **Quality & Verification (Main)** | Business & Product, Test Automation | [tester.md](docs/tester.md) |
| 5 | **Trần Vũ Giang Anh** | `teiusoa@gmail.com` |`teiusoa-web` | **Technical Research & AI/Odoo Co-Dev (Main)** | Business & Product, Quality & Verification | [odoo_research.md](docs/odoo_research.md), [ai_research.md](docs/ai_research.md), [feasibility_poc.md](docs/feasibility_poc.md) |

> **Quy trình Git của nhóm** — Nhận task Jira, tạo issue, tách nhánh `issue-<số>-<tên-ngắn>` từ `origin/staging` rồi mở PR vào `staging` có `Closes #<số>`. Dev tạo issue `[QA Test]` và ghi số vào PR trước khi merge. Không tự mở PR vào `main`: báo Quang để kiểm tra và quyết định. Xem [quy trình đầy đủ](AGENTS.md) ở mục 5 và [các bước gửi mã](docs/sgs-team.md).

---

## 4. Cấu trúc Tài liệu & Mã nguồn

```text
SGS/
├── README.md                              # Tổng quan, Document Owners & hướng dẫn môi trường
├── AGENTS.md                              # Quy tắc kỹ thuật & bảo mật cho AI coding agents / thành viên
├── .gitignore                             # Chặn .env, API keys, cache Python, filestore
├── .github/workflows/ci.yml              # Kiểm thử PR và bản sau khi nhập staging
├── scripts/poc03_ai_tool_calling.py       # Thử nhà cung cấp riêng, mặc định gọi trực tuyến
├── scripts/ci/                            # Kiểm tra tệp, Odoo, đồng thời và Chrome
├── docker-compose.yml                     # Odoo 19 và PostgreSQL 16
├── docker-compose.team.yml                # Bản thử nhóm với AI mô phỏng
├── .env.example                           # Mẫu biến môi trường (DB, Odoo 19, GEMINI_API_KEY, GROK_API_KEY)
├── odoo_addons/sgs/                      # Addon Odoo, giao diện OWL và kiểm thử
├── report/
│   ├── D3.pdf
│   ├── D4.pdf
│   └── Hệ thống SCM và Kho vận Thông minh trên Odoo & AI-1.pdf
└── docs/
    ├── sgs-team.md                        # Khởi động, nhánh cá nhân và cách gửi PR
    ├── sgs-integration.md                 # Dashboard, Chat, API, luồng nghiệp vụ và bàn giao
    ├── project_brief.md                   # Tóm tắt dự án & phạm vi
    ├── business_analysis.md               # Phân tích nghiệp vụ As-Is/To-Be, Actors, Rules & Swimlane
    ├── srs.md                             # Đặc tả yêu cầu phần mềm SRS (ánh xạ Phase 1 MVP & Phase 2 SCM)
    ├── architecture.md                    # Kiến trúc giải pháp, thiết kế AI & kiểm chứng source Odoo 19
    ├── tester.md                          # Kế hoạch kiểm thử, TC-SGS-001..023 và các ca mở rộng
    ├── odoo_research.md                   # Nghiên cứu mở rộng Odoo 19 cho Phase 2 (Purchase/Sales/Barcode/FIFO-AVCO)
    ├── ai_research.md                     # Nghiên cứu Google Gemini & xAI Grok API, Prompt & Failure Modes
    ├── feasibility_poc.md                 # Kế hoạch & bằng chứng thử nghiệm POC trước Session 5
    ├── project_plan_backlog.md            # Lộ trình 7 tuần (9h/tuần/người) & Backlog Jira chi tiết (S5–S19)
    └── jira_backlog_sgs.csv               # File CSV chuẩn để import thẳng Backlog lên Jira
```

## 5. Chạy trên máy phát triển với Docker Compose (SGS-13)

Dev trong nhóm dùng [bản nhóm](docs/sgs-team.md). Chỉ dùng các bước dưới đây khi cần cấu hình cơ sở. Khi tạo DB, chọn **Demo data** để có kho và sản phẩm mẫu. [Bản nhóm](docs/sgs-team.md) dùng cả hai tệp Compose, cổng `18080` và DB thử `sgs_team_demo` để tập quy trình điều chuyển. Các bước dưới đây dùng riêng `docker-compose.yml`, cổng mặc định `8069` và DB `sgs_odoo19`. Cấu hình cơ sở mặc định tắt Chat API nhưng vẫn có tra cứu trực tiếp. Cả hai dùng [addon SGS](odoo_addons/sgs/__manifest__.py) với `base`, `web`, `stock` và chỉ mở web trên máy chạy Docker.

### 5.1. Chuẩn bị một lần

1. Mở Docker Desktop ở chế độ Linux containers. Cần hai image `odoo:19.0` và `postgres:16`. Mở PowerShell tại thư mục có README này.
2. Nếu chưa có `.env`, chạy lệnh bên dưới để sao chép mẫu. Đặt hai chuỗi ngẫu nhiên dài, khác nhau cho `POSTGRES_PASSWORD` và `ODOO_ADMIN_PASSWD` trước khi chạy. Dùng chữ Latin, số, dấu gạch dưới hoặc gạch ngang. Không dùng giá trị mẫu và không đưa `.env` vào Git.
3. Giữ `POSTGRES_HOST=db`, `POSTGRES_PORT=5432`. Dùng `POSTGRES_DB=sgs_odoo19` làm tên khi tạo dữ liệu trên giao diện. PostgreSQL khởi tạo DB hệ thống `postgres` để Odoo tự tạo DB ứng dụng. Nếu đổi tên, thay tên ở các lệnh dưới. Nếu cổng 8069 đang bận, đổi `ODOO_PORT` và mở đúng cổng mới.

```powershell
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

### 5.2. Khởi động và cài SGS

```powershell
docker compose config --quiet
docker compose up -d --wait
docker compose ps
docker compose exec web ls /mnt/extra-addons/sgs
```

1. Mở [trang quản lý cơ sở dữ liệu](http://127.0.0.1:8069/web/database/manager). Chọn tạo DB mới nếu chưa có. Nhập `ODOO_ADMIN_PASSWD` vào Master Password, đặt tên `sgs_odoo19` và chọn email, mật khẩu riêng cho người quản trị Odoo. Mật khẩu PostgreSQL chỉ dùng cho kết nối giữa hai container.
2. Đăng nhập, mở **Ứng dụng**, tìm `sgs` rồi kích hoạt **SGS - Smart SCM & Warehouse**. Nếu thiếu, bật chế độ nhà phát triển, cập nhật danh sách ứng dụng và bỏ bộ lọc mặc định.
3. Hoặc dùng lệnh cài dưới đây trên DB vừa tạo thay cho nút kích hoạt. Chỉ khởi động lại dịch vụ sau khi lệnh cài kết thúc thành công.

```powershell
docker compose stop web
docker compose run --rm web odoo -d sgs_odoo19 -i sgs --stop-after-init --no-http
docker compose up -d --wait web
```

4. Trong **Cài đặt → Người dùng**, chọn tài khoản nội bộ thử, cấp quyền đọc Tồn kho, **SGS Chat → Chat User** và **Allowed Warehouses** thuộc công ty hiện tại. Lưu và tải lại. Mở [SGS → Tổng quan](http://127.0.0.1:8069/odoo/sgs-home), chọn **Trợ lý SGS**. Thử **Tổng quan tồn kho** hoặc nhập một mã `SKU-` đang có. Máy mới có thể chưa có kho được cấp hoặc sản phẩm phù hợp. Xem [điều kiện dữ liệu](docs/sgs-integration.md).

### 5.3. Sau khi đổi mã

Chỉ sửa Python thì khởi động lại `web`. Khi sửa XML, quyền, manifest hoặc danh sách tài nguyên, nâng cấp DB thử đã cài rồi tải lại trang bằng Ctrl+F5.

```powershell
docker compose stop web
docker compose run --rm web odoo -d sgs_odoo19 -u sgs --stop-after-init --no-http
docker compose up -d --wait web
docker compose logs --tail 50 web
```

Dùng `docker compose stop` để tạm dừng và `docker compose up -d --wait` để mở lại. Giữ cả hai volume dữ liệu. Sửa biến mật khẩu PostgreSQL trong cấu hình không tự đổi mật khẩu của DB đã tồn tại. Đây là môi trường phát triển cục bộ. Không công khai cổng hoặc dùng lại bí mật thử khi triển khai thật.
