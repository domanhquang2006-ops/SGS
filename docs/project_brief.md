# SGS — Tóm tắt Dự án (Project Brief)

> **Nhóm thực hiện:** **SGSiverTeam** (5 thành viên — xem [README.md](../README.md))  
> **Owner:** Lê Duy Khánh — Team Leader & Business/Product (Main)  
> **Nguồn định hướng:** [Báo cáo đề tài gốc PDF](../report/H%E1%BB%87%20th%E1%BB%91ng%20SCM%20v%C3%A0%20Kho%20v%E1%BA%ADn%20Th%C3%B4ng%20minh%20tr%C3%AAn%20Odoo%20%26%20AI-1.pdf) · Bộ hướng dẫn D3 AntKing × ITC (Slide 7 & Slide 8)
> **Bản phát triển ngày 17/12/2026** — Đã chạy [Dashboard và Trợ lý SGS](sgs-integration.md) trên Odoo 19 với dữ liệu kho. Phần AI và đề xuất điều chuyển là mục tiêu tích hợp kế tiếp.

---

## 1. Tên Dự án & Bài toán Nghiệp vụ
* **Tên dự án:** **SGS** — Hệ thống Quản lý Chuỗi cung ứng (SCM) và Kho vận Thông minh trên **Odoo 19 Community** tích hợp **AI Chatbot**.
* **Lĩnh vực (Business Domain):** Quản lý chuỗi cung ứng (`Inventory`, `Purchase`, `Sales`, `Stock Valuation`) cho mô hình **Tổng kho Phân phối B2B (`Wholesale Distribution Hub`)** — nhập hàng số lượng lớn từ Công ty sản xuất / Nhà cung cấp, lưu trữ đa kho và xuất phân phối cho Siêu thị, Chuỗi bán lẻ và Kênh Thương mại điện tử.
* **Đối tượng sử dụng mục tiêu (Target Users):**
  1. **Quản trị viên (`ROLE-ADMIN`):** Cài đặt addon `sgs`, cấu hình nhóm quyền, môi trường và API keys.
  2. **Quản lý Chuỗi cung ứng (`ROLE-SCM-MGR`):** Điều hành đa kho, tuyến điều chuyển, Reordering Rules, định giá `FIFO/AVCO`, duyệt kiểm kê và xác nhận đề xuất từ AI.
  3. **Chuyên viên Mua hàng (`ROLE-PURCHASE`):** Quản lý NCC, xử lý cảnh báo thiếu hàng, lập `RFQ/PO`.
  4. **Điều phối Đơn (`ROLE-SALES`):** Tiếp nhận `SO` từ Siêu thị/TMĐT, chọn kho vùng còn tồn khả dụng.
  5. **Nhân viên Kho (`ROLE-WH-STAFF`):** Quét Barcode Nhập/Xuất/Điều chuyển/Kiểm kê và tra cứu tồn kho theo kho được gán.

---

## 2. Giá trị Cốt lõi & Đóng góp của AI Chatbot
| Điểm nghẽn thực tế (Pain Point) | Giải pháp của SGS | Đóng góp cụ thể của AI Chatbot |
| :--- | :--- | :--- |
| Tra cứu tồn đa kho và lập phiếu điều chuyển thủ công qua nhiều màn hình. | Custom addon `odoo_addons/sgs` tích hợp khung chat ngay trong Odoo Backend. | Hiểu tiếng Việt tự nhiên, gọi tool `find_products`, `get_stock_summary` theo quyền `env.user` và tạo đề xuất điều chuyển nháp (`prepare_transfer_draft`) có xác nhận người dùng. |
| Nhầm mã SKU/biến thể khi nhập hàng từ hãng hoặc đóng kiện giao Siêu thị/TMĐT. | Tích hợp màn hình **Custom Barcode Scanner** (USB HID / Camera Web) tương thích Odoo 19 Community. | — *(Xử lý xác định 100% bằng OWL/Odoo ORM để đảm bảo tốc độ và độ chính xác).* |
| Kho vùng thiếu hàng trong khi Kho Tổng còn dư; đặt NCC cảm tính. | **Smart Reordering Rules 2 tầng**: ưu tiên kéo hàng dư từ `WH-CENTRAL` trước khi sinh `RFQ` mua NCC. | Hỗ trợ tra cứu cảnh báo thiếu hàng, giải thích gợi ý `Min/Max` và tạo nháp `RFQ` chờ Manager/Purchase xác nhận (Phase 2). |
| Giá nhập biến động từng đợt gây sai lệch giá vốn hàng bán (`COGS`). | Cấu hình song song **FIFO** và **AVCO** theo `product.category` trên Odoo 19. | Chỉ trả lời số liệu giá vốn cho `SCM Manager` / `Purchase Officer`, chặn hoàn toàn với `Warehouse` / `Sales` ở server-side. |

---

## 3. Đối chiếu Yêu cầu Chính thức của Mentor (Official Brief Alignment — Slide 7)
| Mã yêu cầu | Yêu cầu bắt buộc từ Mentor | Cách SGS đáp ứng |
| :--- | :--- | :--- |
| **OFF-01** | AI Chatbot tích hợp trong custom module Odoo Community cài đặt được. | Đóng gói toàn bộ trong `odoo_addons/sgs` (phụ thuộc `stock` ở MVP; mở rộng `purchase`, `sale_management`, `stock_account` ở Phase 2). |
| **OFF-02** | Python là ngôn ngữ chính, code sạch và có cấu trúc. | Phân lớp rõ `models/`, `services/`, `controllers/`, `security/`, `views/`, `static/src/`, `tests/` theo `architecture.md` & `AGENTS.md`. |
| **OFF-03** | Module hỗ trợ workflow nghiệp vụ thực tế của đề tài. | Bao phủ đầy đủ luồng tra cứu tồn, điều chuyển nháp (MVP) và chuỗi Mua hàng → Kho Barcode → Phân phối → FIFO/AVCO → Reorder 2 tầng (Phase 2). |
| **OFF-04** | Baseline: Python 3.x, Odoo 19 Community, AI API. | Dùng Python 3.12, Odoo 19 Community, PostgreSQL 15+. Đề xuất **Google Gemini API (Free Tier)** làm chính và **xAI Grok API** dự phòng để tối ưu chi phí sinh viên (báo cáo xác nhận Mentor tại D3). |
| **OFF-05** | Nhóm tự cấp API key, tuyệt đối không commit secret lên Git. | Quản lý qua `.env` (chặn bởi `.gitignore`), chỉ commit `.env.example`. |
| **OFF-06** | Có Live Demo, giải thích được mã nguồn và nộp báo cáo chi tiết. | Đưa vào Sprint 4 (Tuần 7 / Session 18–19) kèm bộ `Test Report`, `User Guide`, `Known Issues`. |

---

## 4. Phạm vi 2 Giai đoạn & Loại trừ (Scope & Out of Scope)
* **Trong phạm vi — Phase 1 (MVP Lõi, Tuần 1–2 / S5–S8):** Module `odoo_addons/sgs` trên Odoo 19 Community với 2 kho (`WH-A`, `WH-B`), phân quyền theo kho, Chat UI OWL, 3 AI Tools (`find_products`, `get_stock_summary`, `prepare_transfer_draft`), `sgs.transfer.proposal` (hiệu lực 10 phút, chống gửi trùng), tạo `stock.picking` trạng thái `draft` và fallback khi AI lỗi (`MVP-01..10`, `TC-SGS-001..012`).
* **Trong phạm vi — Phase 2 (Full SCM, Tuần 3–6 / S9–S16):** Mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), `Purchase`, `Sales` phân phối đa kho, `Custom Barcode Community`, định giá `FIFO/AVCO`, `Smart Reordering Rules 2 tầng`, và mở rộng AI Tools Phase 2 theo phân quyền 5 vai trò.
* **Ngoài phạm vi khóa học (Out of Scope):** *Prophet/XGBoost*, *Vector DB/RAG*, *Celery/Redis*, *PostgreSQL Read Replica*, *kết nối API sàn TMĐT thật / ERP Siêu thị ngoài*, *GPS/3PL*, *MRP/BOM* và *AI tự Validate/Confirm chứng từ* (chi tiết xem bảng Scope List tại [srs.md](./srs.md#13-scope-list--phạm-vi-sản-phẩm-theo-nhóm-chức-năng-in-scope--out-of-scope)).

---

## 5. Kết quả Kỳ vọng (Expected Outcomes)
1. Custom addon `odoo_addons/sgs` cài đặt sạch bằng 1 lệnh trên Odoo 19 Community (Docker Compose).
2. Vượt qua 100% bộ ca kiểm thử MVP (`TC-SGS-001..012`) và các luồng mở rộng Phase 2 (`Purchase`, `Sales`, `Barcode`, `FIFO/AVCO`, `Smart Reorder 2 tầng`).
3. Toàn bộ 5 thành viên hiểu rõ kiến trúc, có lịch sử commit minh bạch và demo trôi chảy kịch bản 5 vai trò trước Mentor.
