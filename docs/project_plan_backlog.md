# SGS — Kế hoạch Dự án & Backlog Phát triển (Session 5–19)

> **Owner:** Role 5 — QA, Planning & Engineering *(xem [README.md](../README.md))*  
> **Chuẩn tham chiếu:** Slide 19 & Slide 20 (15 buổi Development từ Session 5 đến Session 19, kết thúc trước Tết cuối tháng 01/2027).

---

## 1. Lộ trình theo Mốc (Milestones)

| Mốc | Session | Phạm vi trọng tâm | Tiêu chí qua mốc |
| :--- | :--- | :--- | :--- |
| **M0 — Pre-Dev Readiness** | S1–S4 (Hạn CN 13/12/2026) | Hoàn thiện D3 docs, đồng bộ SRS ↔ Architecture ↔ Tester, chạy POC cơ bản. | Mentor duyệt **Ready** |
| **M1 — MVP Lõi (`MVP-01..10`)** | S5–S8 | Môi trường Docker Odoo 19, module `sgs`, phân quyền theo kho, 2 kho (`WH-A`, `WH-B`), Chat UI + Gemini/Grok (`find_products`, `get_stock_summary`, `prepare_transfer_draft` + Confirm). | Pass toàn bộ `TC-SGS-001..012` |
| **M2 — Core SCM Mở rộng** | S9–S12 | Mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), `Purchase`, `Sales` phân phối Siêu thị/TMĐT, định giá **FIFO/AVCO** và **Custom Barcode Community**. | Chạy trọn luồng PO→Nhập Barcode→FIFO/AVCO và SO→Xuất Barcode |
| **M3 — Smart Reorder & AI Mở rộng** | S13–S16 | Smart Reordering Rules 2 tầng (Điều chuyển trước → RFQ sau), gợi ý Min/Max, mở rộng AI Tools cho cảnh báo/giá vốn/RFQ có Confirm. | Kho thiếu tự ưu tiên kéo từ Kho Tổng; AI gợi ý & tạo nháp RFQ |
| **M4 — Verification & Demo Day** | S17–S19 (Cuối 01/2027) | Regression, Security, Concurrency Test, đối chiếu FIFO/AVCO, tài liệu Delivery (`Test Report`, `User Guide`) & Live Demo. | Bảo vệ thành công trước Mentor |

---

## 2. Backlog Công việc Chi tiết (Session 5–19)

| ID | Task cụ thể & Đầu ra | Liên kết | Phụ thuộc | Owner | Session | DoD |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- |
| **T-01** | Dựng `docker-compose.yml` (Odoo 19 Community + PostgreSQL) dùng `.env.example`. | `FR-AUTH-001` | M0 Ready | Role 5 | S5 | Cả 5 máy `docker compose up` chạy được Odoo 19 |
| **T-02** | Khởi tạo skeleton `odoo_addons/sgs` (manifest, `security/`, `models/`, `controllers/`, `views/`, `tests/`). | `MVP-01` | T-01 | Role 4 | S5 | Cài sạch module `sgs` phụ thuộc `stock` không lỗi |
| **T-03** | Cài đặt phân quyền SGS (nhóm xác nhận tạo phiếu, cấu hình kho được phép theo user) & bộ dữ liệu thử (`WH-A`, `WH-B`, `SKU-*`). | `FR-AUTH-002`, `TC-SGS-006` | T-02 | Role 4/5 | S5–S6 | `sgs_qa_staff_a` bị chặn xem `WH-B` ở server-side |
| **T-04** | Xây dựng 3 MVP Tools (`find_products`, `get_stock_summary`, `prepare_transfer_draft`) + model `sgs.transfer.proposal` (TTL 10 phút, chống trùng). | `FR-AI-002..004`, `MVP-02..10` | T-03 | Role 3/4 | S6–S7 | Kiểm tra `state == 'draft'` sau `create()`, double-click không tạo trùng |
| **T-05** | Xây dựng AI Adapter (Gemini chính, Grok fallback, timeout `25s`) & Giao diện Chat OWL trong Odoo kèm nút Xác nhận/Hủy. | `FR-AI-001`, `TC-SGS-009` | T-04 | Role 4 | S7–S8 | Demo trọn vẹn `TC-SGS-001..012` trên môi trường test |
| **T-06** | Mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), `Purchase` (RFQ/PO) và `Sales` (đơn phân phối đa kho Siêu thị/TMĐT). | `FR-WH-001`, `FR-PUR-*`, `FR-SAL-*` | T-05 | Role 2/3 | S9–S10 | Tạo PO→Receipt và SO→Delivery giữ chỗ `Reserved` chuẩn |
| **T-07** | Cấu hình & kiểm chứng định giá tồn kho **FIFO** và **AVCO** theo `product.category` (`stock_account`). | `FR-VAL-001..002` | T-06 | Role 3 | S10–S11 | Số liệu giá vốn xuất & tồn cuối khớp tính tay |
| **T-08** | Xây dựng Custom Barcode Scanner UI (USB HID + Camera Web) cho Nhập, Xuất, Điều chuyển, Kiểm kê + khóa quyền `Apply` kiểm kê cho `SCM Manager`. | `FR-BAR-001..002` | T-06 | Role 4 | S11–S12 | Quét mã tăng đúng số lượng; quét sai SKU/vượt báo lỗi |
| **T-09** | Cài đặt `Smart Reordering Rules` 2 tầng (Điều chuyển từ `WH-CENTRAL` trước → `RFQ` NCC sau) & tính gợi ý Min/Max từ sức bán. | `FR-REO-001..003` | T-06 | Role 2/3 | S13–S14 | Kho HCM `< Min` tự sinh nháp Transfer nếu Tổng dư |
| **T-10** | Mở rộng AI Tools cho Phase 2 (cảnh báo thiếu hàng, giá vốn theo quyền Manager/Purchase, đề xuất nháp RFQ) & cập nhật phân quyền 5 vai trò. | `FR-AI-005`, `FR-AUTH-003` | T-07, T-09 | Role 3/4 | S15–S16 | `Warehouse/Sales` bị chặn hỏi giá vốn FIFO/AVCO |
| **T-11** | Chạy toàn bộ bộ kiểm thử `tester.md` + test Phase 2 (`FIFO/AVCO`, `Barcode`, `Smart Reorder`, `Concurrency`), fix bug & lập `Test Report`. | Toàn bộ `TC-*` | T-01..T-10 | Role 5 + Cả nhóm | S17–S18 | 0 lỗi Critical/High còn mở; có bằng chứng test |
| **T-12** | Hoàn thiện tài liệu bàn giao (`User Guide`, `Known Issues`), kiểm tra sạch secret trên Git & diễn tập Live Demo Day. | Mục tiêu khóa học | T-11 | Cả nhóm | S19 | Demo end-to-end 5 vai trò thành công |

