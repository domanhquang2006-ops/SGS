# AGENTS.md — Quy tắc Dự án SGS cho AI Coding Agents & Thành viên Nhóm

File này quy định tiêu chuẩn kỹ thuật, ranh giới kiến trúc và quy tắc bảo mật bắt buộc cho dự án **SGS** (Chuyên đề Python ITC × AntKing 2026).

---

## 1. Ngữ cảnh & Tech Stack Bắt buộc
* **Dự án:** **SGS** — Hệ thống Quản lý Chuỗi cung ứng (SCM) và Kho vận Thông minh trên nền tảng **Odoo 19 Community** tích hợp **AI Chatbot** (mô hình Tổng kho Phân phối cho Siêu thị, Chuỗi bán lẻ & Kênh TMĐT).
* **Stack:** Python 3.x · Odoo 19 Community (custom addon `odoo_addons/sgs`, không phụ thuộc module Enterprise như `stock_barcode`) · PostgreSQL · OWL / XML / QWeb · Google Gemini API (chính, Free Tier) & xAI Grok API (dự phòng).
* **Tài liệu nguồn (Single Source of Truth):**
  * [README.md](README.md) · [project_brief.md](docs/project_brief.md)
  * [business_analysis.md](docs/business_analysis.md) · [srs.md](docs/srs.md)
  * [architecture.md](docs/architecture.md) · [tester.md](docs/tester.md)
  * [odoo_research.md](docs/odoo_research.md) · [ai_research.md](docs/ai_research.md) · [feasibility_poc.md](docs/feasibility_poc.md) · [project_plan_backlog.md](docs/project_plan_backlog.md)

---

## 2. Ranh giới Kỹ thuật & An toàn Bắt buộc (Đồng bộ `architecture.md`)
1. **Không sửa mã nguồn lõi Odoo:** Mọi tùy biến nằm trong `odoo_addons/sgs/` dưới dạng custom addon độc lập. Không tạo thư mục/file rỗng khi chưa triển khai.
2. **Ràng buộc dữ liệu Odoo 19 đã kiểm chứng (Mục 19 `architecture.md`):**
   * Hàng hóa theo dõi tồn trong Odoo 19 dùng `type = 'consu'` + `is_storable = True` (không dùng `type = 'product'` của phiên bản cũ).
   * **Không** gọi `stock.quant._get_available_quantity()` trực tiếp cho AI vì hàm này dùng `self.sudo()`. Tổng hợp tồn kho phải chạy ORM trong ngữ cảnh `env.user`.
   * **Không** ghi trực tiếp vào `stock.quant` hoặc giá vốn. Mọi thay đổi tồn kho đi qua quy trình chuẩn (`stock.picking`, `stock.move`, `button_validate()`).
   * Khi tạo phiếu nháp từ `stock.picking.create()`, không truyền `quantity` thực hiện, `move_line_ids` hoặc `additional=True`, và **phải kiểm tra lại `state == 'draft'`** trước khi commit transaction (tránh `_autoconfirm_picking()`).
3. **Ranh giới Trusted vs Untrusted với AI:**
   * LLM (Gemini / Grok) và nội dung prompt là **untrusted**. Cấm sinh SQL/Python/ORM tùy ý.
   * Chatbot chỉ gọi các Tool được đăng ký trước (`find_products`, `get_stock_summary`, `prepare_transfer_draft` ở MVP và các tool mở rộng đã duyệt ở Phase 2).
   * Mọi công cụ chạy bằng `request.env.user` và kiểm tra quyền sở hữu/kho phía server; không dùng `sudo()` lách quyền.
   * Thao tác ghi qua Chatbot **chỉ tạo phiếu ở trạng thái Nháp (`Draft`/`RFQ`)** sau khi người dùng bấm nút **Xác nhận** trên đề xuất còn hiệu lực (và chống double-submit).
4. **Không bịa model/field chưa kiểm chứng:** Các model thuộc Phase 2 (`stock_account` FIFO/AVCO, `stock.warehouse.orderpoint`, `stock.move.line` Barcode) phải được kiểm chứng trên source Odoo 19 ở `docs/odoo_research.md` trước khi viết code.

---

## 3. Bảo mật & Quản lý Bí mật
* Tuyệt đối **không** commit `GEMINI_API_KEY`, `GROK_API_KEY`, mật khẩu PostgreSQL, `ODOO_ADMIN_PASSWD` hay session token vào code, tài liệu hoặc Git.
* Đọc secrets từ `.env` (chỉ đẩy `.env.example` lên Git); không ghi API Key hoặc dữ liệu nhạy cảm vào log hay trả traceback ra giao diện/LLM.

---

## 4. Quy ước Lập trình & Git Workflow
* Tạo nhánh theo tính năng/tài liệu (`docs/...`, `feat/...`, `fix/...`) và mở Pull Request để nhóm review trước khi merge vào `main`.
* Không ghi đè file tài liệu của vai trò khác khi chưa thống nhất; giữ nguyên mã tham chiếu (`MVP-*`, `FR-*`, `TC-SGS-*`) nhất quán giữa `srs.md`, `architecture.md` và `tester.md`.

