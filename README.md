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

## 3. Phân công Sở hữu Tài liệu (Document Owners — D3)

> **Lưu ý cho nhóm:** Xác nhận và bổ sung đầy đủ họ tên/vai trò của cả 5 thành viên trước khi merge PR lên `main` (Slide 4).

| Role (Slide 6) | Thành viên / GitHub | Tài liệu sở hữu chính |
| :--- | :--- | :--- |
| **Role 1** — Product & Scope | `leduykhanhdevs` *(xác nhận tên đầy đủ)* | [project_brief.md](docs/project_brief.md), [Báo cáo đề tài gốc PDF](report/H%E1%BB%87%20th%E1%BB%91ng%20SCM%20v%C3%A0%20Kho%20v%E1%BA%ADn%20Th%C3%B4ng%20minh%20tr%C3%AAn%20Odoo%20%26%20AI-1.pdf) |
| **Role 2** — Business & SRS | `TriKiet` *(cập nhật GitHub username)* | [business_analysis.md](docs/business_analysis.md), [srs.md](docs/srs.md) |
| **Role 3** — Technical Research | Thành viên nhóm *(cập nhật tên & GitHub)* | [odoo_research.md](docs/odoo_research.md), [ai_research.md](docs/ai_research.md), [feasibility_poc.md](docs/feasibility_poc.md) |
| **Role 4** — Solution Architect | `Do Manh Quang` (`domanhquang2006-ops`) | [architecture.md](docs/architecture.md) |
| **Role 5** — QA, Planning & Eng | `tnha4209-cmyk` *(xác nhận tên & đầu mối Planning)* | [tester.md](docs/tester.md), [project_plan_backlog.md](docs/project_plan_backlog.md), [README.md](README.md), [AGENTS.md](AGENTS.md) |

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
    └── project_plan_backlog.md            # Lộ trình & Backlog chi tiết Session 5–19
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

