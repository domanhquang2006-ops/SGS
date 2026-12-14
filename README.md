# SGS — Hệ thống Quản lý Chuỗi cung ứng (SCM) & Kho vận Thông minh trên Odoo 19 Community & AI

> **Đề tài:** Xây dựng hệ thống quản lý chuỗi cung ứng (SCM) và kho vận thông minh cho doanh nghiệp bán lẻ / thương mại điện tử (mô hình Tổng kho Phân phối cho Siêu thị, Chuỗi bán lẻ & Kênh TMĐT).  
> **Khóa học:** Chuyên đề Python — ITC × AntKing Group (2026)  
> **Giai đoạn hiện tại:** D3 — Pre-Development Documentation (Hạn nộp: Chủ nhật 13/12/2026)

---

## 1. Tổng quan dự án

**SGS** là giải pháp quản lý chuỗi cung ứng và kho vận thông minh đóng gói dưới dạng custom addon (`odoo_addons/sgs`) cài đặt được trên **Odoo 19 Community** (Python 3.x + PostgreSQL), tích hợp **AI Chatbot** (Google Gemini API Free Tier làm chính, xAI Grok API dự phòng) phục vụ mô hình Tổng kho Phân phối B2B:
* **Phase 1 (MVP Lõi — `MVP-01..10`):** Chat tiếng Việt ngay trong Odoo Backend để tra cứu tồn kho (`find_products`, `get_stock_summary`) và đề xuất lập phiếu điều chuyển nội bộ nháp (`prepare_transfer_draft`) với cơ chế xác nhận người dùng, chống gửi trùng, kiểm soát quyền `env.user` và fallback lỗi AI.
* **Phase 2 (Mở rộng SCM theo Đề tài):** Mở rộng đầy đủ 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), **Mua hàng (`Purchase`)**, **Phân phối đa kho (`Sales`)**, **Quét mã vạch tương thích Odoo Community (`Barcode`)**, **Định giá tồn kho (`FIFO` / `AVCO`)** và **Tái đặt hàng thông minh 2 tầng (`Reordering Rules`)**.

---

## 2. Công nghệ sử dụng (Baseline Stack)

| Thành phần | Công nghệ / Phiên bản | Ghi chú |
| :--- | :--- | :--- |
| **ERP Platform** | Odoo 19 Community | Custom addon `sgs` (`LGPL-3` core `stock`, không dùng module trả phí Enterprise) |
| **Backend Language** | Python 3.x | Giao tiếp DB hoàn toàn qua Odoo ORM trong ngữ cảnh `env.user` |
| **Database** | PostgreSQL | Quản lý giao dịch ACID |
| **Frontend UI** | Odoo Web Client (XML, QWeb, JavaScript/OWL) | Giao diện Chat + Confirmation Card & Custom Barcode Scanner |
| **AI Provider** | Google Gemini API (chính, Free Tier) & xAI Grok API (dự phòng) | Đề xuất tối ưu chi phí sinh viên (báo cáo xác nhận Mentor theo Slide 7); hỗ trợ Tool Calling |

---

## 3. Thông tin Nhóm & Phân công Sở hữu (SGSiverTeam)

Nhóm **SGSiverTeam** phân công 5 mảng sở hữu chính theo hướng dẫn Buổi 2 (Slide 3–4) kết hợp quy tắc *Every member remains an AI-first developer* (mỗi thành viên chịu trách nhiệm chính 1 mảng và cùng tham gia phát triển, review, kiểm thử):

| STT | Họ và tên | Email | GitHub | Vai trò & Mảng sở hữu chính (Main) | Mảng phối hợp (Support) | Tài liệu sở hữu chính (D3) |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Lê Duy Khánh** | `khanhdevs19@gmail.com` | `leduykhanhdevs` | **Team Leader & Delivery** · **Business & Product (Main)** | Planning, Demo & Mentor Sync | [project_brief.md](docs/project_brief.md), [project_plan_backlog.md](docs/project_plan_backlog.md), [Báo cáo đề tài gốc PDF](report/H%E1%BB%87%20th%E1%BB%91ng%20SCM%20v%C3%A0%20Kho%20v%E1%BA%ADn%20Th%C3%B4ng%20minh%20tr%C3%AAn%20Odoo%20%26%20AI-1.pdf) |
| 2 | **Đỗ Mạnh Quang** | `domanhquang2006@gmail.com` | `domanhquang2006-ops` | **Architecture (Main)** | Business & Product, Quality & Verification | [architecture.md](docs/architecture.md), [AGENTS.md](AGENTS.md) |
| 3 | **Lê Trí Kiệt** | `kiet.le205thll@gmail.com` | `kietle205thll-bot` | **Odoo Module, Deployment & Release (Main)** | Business & Product (SRS), Architecture | [business_analysis.md](docs/business_analysis.md), [srs.md](docs/srs.md), [README.md](README.md) |
| 4 | **Quỳnh Vương Thanh Nhã** | `tnha4209@gmail.com` | `tnha4209-cmyk` | **Quality & Verification (Main)** | Business & Product, Test Automation | [tester.md](docs/tester.md) |
| 5 | **Trần Vũ Giang Anh** | `teiusoa@gmail.com` | *(cập nhật khi push commit đầu tiên)* | **Technical Research & AI/Odoo Co-Dev (Main)** | Business & Product, Quality & Verification | [odoo_research.md](docs/odoo_research.md), [ai_research.md](docs/ai_research.md), [feasibility_poc.md](docs/feasibility_poc.md) |

> **Quy tắc Git (Slide 4 — D3):** Mọi thành viên phải có lịch sử commit rõ ràng trên repository chung; làm việc trên nhánh riêng (`docs/*`, `feat/*`, `fix/*`) và mở Pull Request để thành viên khác duyệt trước khi merge vào `main`.

---

## 4. Cấu trúc Tài liệu & Mã nguồn

```text
SGS/
├── README.md                              # Tổng quan, Document Owners & hướng dẫn môi trường
├── AGENTS.md                              # Quy tắc kỹ thuật & bảo mật cho AI coding agents / thành viên
├── .gitignore                             # Chặn .env, API keys, cache Python, filestore
├── .env.example                           # Mẫu biến môi trường (DB, Odoo 19, GEMINI_API_KEY, GROK_API_KEY)
├── report/
│   └── Hệ thống SCM và Kho vận Thông minh trên Odoo & AI-1.pdf
└── docs/
    ├── project_brief.md                   # Tóm tắt dự án & phạm vi
    ├── business_analysis.md               # Phân tích nghiệp vụ As-Is/To-Be, Actors, Rules & Swimlane
    ├── srs.md                             # Đặc tả yêu cầu phần mềm SRS (ánh xạ Phase 1 MVP & Phase 2 SCM)
    ├── architecture.md                    # Kiến trúc giải pháp, thiết kế AI & kiểm chứng source Odoo 19
    ├── tester.md                          # Kế hoạch kiểm thử & đảm bảo chất lượng (TC-SGS-001..012)
    ├── odoo_research.md                   # Nghiên cứu mở rộng Odoo 19 cho Phase 2 (Purchase/Sales/Barcode/FIFO-AVCO)
    ├── ai_research.md                     # Nghiên cứu Google Gemini & xAI Grok API, Prompt & Failure Modes
    ├── feasibility_poc.md                 # Kế hoạch & bằng chứng thử nghiệm POC trước Session 5
    ├── project_plan_backlog.md            # Lộ trình 7 tuần (9h/tuần/người) & Backlog Jira chi tiết (S5–S19)
    └── jira_backlog_sgs.csv               # File CSV chuẩn để import thẳng Backlog lên Jira
```

*(Thư mục `odoo_addons/sgs/` sẽ được khởi tạo khi bắt đầu lập trình ở Session 5 theo đúng nguyên tắc trong `architecture.md` và `tester.md`.)*

---

## 5. Hướng dẫn Chuẩn bị Môi trường (Development Setup)

1. **Yêu cầu:** Python `3.10+` (`3.12` khuyến nghị cho Odoo 19), PostgreSQL `15+` (hoặc Docker + Docker Compose), mã nguồn Odoo 19 Community và API Key Gemini / Grok.
2. **Tạo file cấu hình cục bộ từ mẫu:**
   ```bash
   cp .env.example .env
   ```
   Điền `POSTGRES_*`, `ODOO_ADMIN_PASSWD`, `GEMINI_API_KEY` (chính) và `GROK_API_KEY` (dự phòng) vào `.env`. **Tuyệt đối không commit `.env` lên Git.**
3. **Khởi chạy & cài đặt module (từ Session 5):** Thiết lập `docker-compose.yml` mount `odoo_addons/`, cài các module chuẩn (`stock`, `purchase`, `sale_management`, `stock_account`) và cài custom addon `sgs`.

