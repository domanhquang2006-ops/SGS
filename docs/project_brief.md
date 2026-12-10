# SGS — Tóm tắt Dự án (Project Brief)

> **Owner:** Role 1 — Product & Scope *(xem [README.md](../README.md))*  
> **Nguồn định hướng:** [Báo cáo đề tài gốc PDF](../report/H%E1%BB%87%20th%E1%BB%91ng%20SCM%20v%C3%A0%20Kho%20v%E1%BA%ADn%20Th%C3%B4ng%20minh%20tr%C3%AAn%20Odoo%20%26%20AI-1.pdf) · Slide 7 & Slide 8 (D3 Guide)

---

## 1. Tên Dự án & Mục tiêu Tổng thể
* **Tên dự án:** **SGS** — Hệ thống Quản lý Chuỗi cung ứng (SCM) và Kho vận Thông minh trên **Odoo 19 Community** tích hợp **AI Chatbot**.
* **Bài toán:** Doanh nghiệp vận hành **Tổng kho Phân phối B2B** nhập hàng số lượng lớn từ nhiều Công ty sản xuất / Nhà cung cấp (`Purchase`), quản lý **đa kho** và xuất phân phối cho các **Siêu thị, Chuỗi bán lẻ và Kênh Thương mại điện tử** (`Sales`).

## 2. Giá trị Cốt lõi & Đóng góp của AI
| Vấn đề thực tế | Giải pháp SGS |
| :--- | :--- |
| Tra cứu tồn kho đa kho và lập phiếu điều chuyển thủ công qua nhiều màn hình. | **AI Chatbot (Gemini / Grok)** tra tồn kho theo phân quyền `env.user` và tạo đề xuất điều chuyển nháp có xác nhận (`MVP-01..10`). |
| Sai sót mã hàng, biến thể khi nhập từ hãng hoặc đóng kiện giao Siêu thị/TMĐT. | Tích hợp quét **Barcode** (USB HID / Camera Web) tương thích Odoo 19 Community cho Nhập, Xuất, Điều chuyển, Kiểm kê. |
| Kho vùng thiếu hàng trong khi Kho Tổng còn dư; đặt NCC cảm tính. | Tùy chỉnh **Reordering Rules 2 tầng**: ưu tiên điều chuyển nội bộ trước khi sinh RFQ mua NCC; gợi ý Min/Max theo sức bán. |
| Biến động giá nhập từng đợt gây sai lệch giá vốn hàng bán (`COGS`). | Theo dõi định giá tồn kho **FIFO / AVCO** theo nhóm sản phẩm trên Odoo. |

## 3. Lộ trình Phạm vi (2 Giai đoạn)
* **Phase 1 (MVP Lõi — Khớp `architecture.md` & `tester.md`):** Module `odoo_addons/sgs` trên Odoo 19 Community với 2 kho (`WH-A`, `WH-B`), chat hỏi tồn (`find_products`, `get_stock_summary`) và tạo phiếu điều chuyển nháp có xác nhận (`prepare_transfer_draft`, hiệu lực 10 phút, chống gửi trùng).
* **Phase 2 (Full SCM theo Đề tài):** Mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), `Purchase`, `Sales` phân phối Siêu thị/TMĐT, `Custom Barcode Community`, `FIFO/AVCO` và `Smart Reordering Rules 2 tầng`.
* **Ngoài phạm vi khóa học 15 buổi:** Không làm `Prophet/XGBoost`, `Vector DB/RAG`, `Celery/Redis`, kết nối API sàn TMĐT thật/ERP Siêu thị ngoài, GPS/3PL hay `MRP/BOM` (xem thêm tại [srs.md](./srs.md#13-phạm-vi-loại-trừ-out-of-scope-cho-khóa-học-15-buổi)).

