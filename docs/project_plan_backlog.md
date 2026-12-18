# SGS — Lộ trình 7 Tuần & Backlog Jira Chi tiết (Session 5–19)

> **Nhóm thực hiện:** **SGSiverTeam** (5 thành viên — xem [README.md](../README.md))  
> **Owner:** Lê Duy Khánh — Team Leader & Business/Product (Main)  
> **Chuẩn tham chiếu:** Bộ hướng dẫn D3 (Slide 19 & Slide 20 — 15 buổi Development S5–S19, hoàn thành trước Tết cuối tháng 01/2027) · Truy vết 100% theo [srs.md](./srs.md), [architecture.md](./architecture.md) và [tester.md](./tester.md).  
> **Jira Board trực tiếp:** https://khanhdevs19.atlassian.net/jira/software/projects/SGS/boards/38/backlog · **File CSV dự phòng:** [jira_backlog_sgs.csv](./jira_backlog_sgs.csv)
> **Đối chiếu 17/12/2026** — [SGS-13](https://khanhdevs19.atlassian.net/browse/SGS-13) và [SGS-20](https://khanhdevs19.atlassian.net/browse/SGS-20) đang ở To Do, giao Lê Trí Kiệt. Đã có addon và khung Chat trong Dashboard ở bản C.1 cục bộ. Còn xác minh Compose trên 5 máy, thống nhất điểm mở chat và hoàn thiện thẻ xác nhận. [Phân chia điểm tích hợp](sgs-integration.md).

---

## 1. Nguyên tắc Lập kế hoạch & Tối ưu bằng AI Agent
* **Khung thời gian:** **7 tuần** (khớp 15 buổi học phát triển S5–S19, 2 buổi/tuần Thứ Ba & Thứ Năm + buổi Demo Day tổng kết).
* **Định mức chuẩn (Baseline Capacity):** **9 giờ / tuần / thành viên** × 7 tuần = **63 giờ / thành viên** (tổng nhóm: **315 giờ** cho 35 task Jira, mỗi thành viên phụ trách đúng **7 task — 21 Story Points**).
* **Cơ chế linh hoạt với AI Agent (Buổi 1 Slide 20):**
  * Mọi thành viên đều làm việc theo quy trình AI-first: `Ticket Jira → Branch (<type>/<JIRA-ID>_<short>) → Load AGENTS.md → AI Plan (Human Approve) → Code → Test → Human Diff Review → PR & Merge`.
  * **Thành viên hoàn toàn có thể chủ động tăng thêm giờ làm việc hoặc hoàn thành sớm hơn định mức 9h/tuần nhờ AI Agent.** Khi xong sớm, thành viên chủ động: (1) Review PR cho đồng đội, (2) Bổ sung unit test / edge-case test, hoặc (3) Kéo sớm task ở Sprint kế tiếp nếu đã đủ điều kiện phụ thuộc.
  * **Quy tắc bắt buộc:** Không để AI tự commit/push lên `main`; mọi thành viên phải tự đọc hiểu diff và giải thích được code/tài liệu mình nộp (Slide 5 D3).

---

## 2. Lộ trình 4 Sprint trong 7 Tuần (Milestones)

| Sprint | Thời gian | Buổi học | Mốc (Milestone) | Mục tiêu & Phạm vi trọng tâm | Kết quả Báo cáo / Demo cuối Sprint | Tiêu chí qua mốc (Exit Gate) |
| :--- | :---: | :---: | :--- | :--- | :--- | :--- |
| **Sprint 1** | Tuần 1–2 | S5–S8 | **M1 — MVP Lõi** (`MVP-01..10`) | Docker Odoo 19, skeleton `sgs`, phân quyền theo kho, 2 kho (`WH-A`, `WH-B`), 3 AI Tools (`find_products`, `get_stock_summary`, `prepare_transfer_draft`), `sgs.transfer.proposal` (TTL 10 phút, chống trùng), Chat UI OWL + Gemini/Grok fallback (`SGS-13`..`SGS-22`). | Demo trực tiếp trên Odoo 19: đăng nhập 2 tài khoản kho, hỏi tồn kho tiếng Việt, hỏi lại khi trùng SKU, tạo đề xuất & bấm Confirm sinh đúng 1 phiếu `draft`, test fallback khi lỗi AI. | Pass 100% `TC-SGS-001..012`; tạo đúng `stock.picking` trạng thái `draft`. |
| **Sprint 2** | Tuần 3–4 | S9–S12 | **M2 — Core SCM & Valuation** | Mở rộng 3 kho (`WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit`), `Purchase` (RFQ/PO + Backorder), `Sales` đa kho (giữ chỗ `Reserved`, chặn xuất âm), định giá **FIFO/AVCO**, phân quyền 5 vai trò & khóa quyền `Apply` kiểm kê (`SGS-23`..`SGS-32`). | Demo trọn luồng PO→Nhập kho→FIFO/AVCO và SO→Giữ chỗ→Xuất kho→COGS; chứng minh tài khoản Kho/Sales bị ẩn giá vốn và không tự `Apply` kiểm kê được. | Chạy trọn luồng PO→Nhập→FIFO/AVCO và SO→Xuất→COGS; ẩn giá vốn với Kho/Sales. |
| **Sprint 3** | Tuần 5–6 | S13–S16 | **M3 — Barcode, Smart Reorder & AI Phase 2** | Custom Barcode Scanner (USB HID + Camera Web) cho Nhập/Xuất/Điều chuyển/Kiểm kê, `Smart Reordering Rules` 2 tầng (Điều chuyển trước → RFQ sau), gợi ý Min/Max và mở rộng 3 AI Tools Phase 2 (`SGS-33`..`SGS-42`). | Demo quét Barcode (tăng `+1`, chặn sai mã/vượt Demand), chạy Reordering 2 tầng ưu tiên kéo hàng từ `WH-CENTRAL`, và hỏi AI cảnh báo thiếu hàng / tạo nháp RFQ có Confirm. | Quét Barcode chặn sai SKU/vượt Demand; Kho vùng thiếu ưu tiên kéo từ `WH-CENTRAL`; AI Phase 2 giữ chặt phân quyền. |
| **Sprint 4** | Tuần 7 | S17–S19 | **M4 — Verification & Live Demo** | Fix bug Critical/High, Full Regression & Security Test, đóng gói release `v1.0.0`, hoàn thiện tài liệu bàn giao (`Test Report`, `User Guide`, `Known Issues`, `Release Notes`) & diễn tập Live Demo 5 vai trò (`SGS-43`..`SGS-47`). | Báo cáo tổng kết cuối khóa, trình bày `Test Report` + `Release Notes` và Live Demo end-to-end 5 vai trò + giải thích mã nguồn trước Mentor. | 0 lỗi Critical/High; bảo vệ & giải thích code thành công trước Mentor. |

---

## 3. Biểu đồ Phân bổ Giờ làm việc (9h/tuần × 7 tuần = 63h/người)

| Thành viên | Mảng sở hữu chính (Main) | T1 | T2 | T3 | T4 | T5 | T6 | T7 | Tổng Task | Tổng Giờ | Story Points |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| **Lê Duy Khánh** | Team Lead & Business/Product | 9h | 9h | 9h | 9h | 9h | 9h | 9h | **7** | **63h** | **21** |
| **Đỗ Mạnh Quang** | Architecture | 9h | 9h | 9h | 9h | 9h | 9h | 9h | **7** | **63h** | **21** |
| **Lê Trí Kiệt** | Odoo Module, Deploy & Release | 9h | 9h | 9h | 9h | 9h | 9h | 9h | **7** | **63h** | **21** |
| **Quỳnh Vương Thanh Nhã** | Quality & Verification | 9h | 9h | 9h | 9h | 9h | 9h | 9h | **7** | **63h** | **21** |
| **Trần Vũ Giang Anh** | Technical Research & AI/Odoo Co-Dev | 9h | 9h | 9h | 9h | 9h | 9h | 9h | **7** | **63h** | **21** |
| **Tổng cả nhóm** | **5 thành viên (AI-First Developers)** | **45h** | **45h** | **45h** | **45h** | **45h** | **45h** | **45h** | **35** | **315h** | **105** |

---

## 4. Backlog Chi tiết trên Jira (Ánh xạ 100% từ SRS)

> **Quy ước Jira:** Project Key = `SGS` · Mỗi task gồm mã Jira (`SGS-13..35`), Epic, Tuần, Người phụ trách (Assignee), Định mức giờ (`9h` — có thể xong sớm hơn nhờ AI Agent), Truy vết SRS/MVP, Phụ thuộc và Tiêu chí hoàn thành (DoD).

### Sprint 1 — Tuần 1–2 (Session 5–8): MVP Lõi (`MVP-01..10`)

| Jira Key | Tuần | Epic | Tên Task (Summary) | Assignee | Giờ (SP) | Truy vết SRS / MVP | Phụ thuộc | Tiêu chí Hoàn thành (Acceptance Criteria / DoD) |
| :--- | :-: | :--- | :--- | :--- | :-: | :--- | :--- | :--- |
| **SGS-13** | T1 | `EPIC-INFRA` | Dựng Docker Compose (Odoo 19 + PostgreSQL) & khởi tạo skeleton addon `odoo_addons/sgs` | Lê Trí Kiệt | 9h (3) | `FR-AUTH-001`, `MVP-01`, `NFR-05` | M0 Ready | Cả 5 máy chạy `docker compose up` dùng `.env.example`; cài sạch addon `sgs` phụ thuộc `stock` không lỗi. |
| **SGS-14** | T1 | `EPIC-AUTH` | Cài đặt phân quyền SGS & cấu hình `allowed_warehouse_ids` theo user ở server-side | Đỗ Mạnh Quang | 9h (3) | `FR-AUTH-001`, `FR-AUTH-002`, `MVP-06`, `MVP-08` | SGS-13 | Có nhóm `group_sgs_chat_user` & `group_sgs_transfer_approver`; nhân viên Kho A bị chặn đọc Kho B ở ORM/Controller. |
| **SGS-15** | T1 | `EPIC-PRODUCT` | Thiết lập dữ liệu nền MVP (2 kho `WH-A`/`WH-B`, sản phẩm `consu` + `is_storable=True`, unique Barcode) | Lê Duy Khánh | 9h (3) | `FR-PROD-001`, `FR-WH-001`, `NFR-05` | SGS-13 | Không lưu trùng Barcode giữa biến thể active; dữ liệu 2 kho và tài khoản mẫu khớp SRS; chốt scope MVP với Mentor. |
| **SGS-16** | T1 | `EPIC-AI` | Thực thi `POC-01`/`POC-03` (Gemini & Grok Tool Calling) & xây lớp `AIAdapter` có timeout `25s` + fallback | Trần Vũ Giang Anh | 9h (3) | `FR-AI-004`, `NFR-04` | SGS-13 | Cập nhật bằng chứng thật vào `feasibility_poc.md`; `AIAdapter` chuyển fallback Grok khi Gemini timeout/429, không lộ key. |
| **SGS-17** | T1 | `EPIC-QA` | Chuẩn bị bộ dữ liệu test MVP (`SKU-DUP`, tài khoản QA) & viết khung `TransactionCase` smoke/auth | Quỳnh Vương Thanh Nhã | 9h (3) | `TC-SGS-001`, `TC-SGS-006` | SGS-13, SGS-14 | Chạy pass test cài đặt module và test chặn quyền chéo kho `sgs_qa_staff_a` trên Odoo test runner. |
| **SGS-18** | T2 | `EPIC-AI` | Xây model `sgs.transfer.proposal` (TTL 10 phút, khóa chống trùng) & tool `prepare_transfer_draft` + Confirm API | Đỗ Mạnh Quang | 9h (3) | `FR-AI-003`, `FR-AI-004`, `MVP-04..10`, `NFR-01`, `NFR-02` | SGS-14 | Kiểm tra `picking.state == 'draft'` ngay sau `create()`; gửi đúp Confirm tạo tối đa 1 phiếu; kiểm tra lại quyền lúc ghi. |
| **SGS-19** | T2 | `EPIC-AI` | Xây 2 tool đọc tồn `find_products` & `get_stock_summary` (ORM `env.user`) & System Prompt chuẩn | Trần Vũ Giang Anh | 9h (3) | `FR-AI-002`, `FR-WH-002`, `MVP-02`, `MVP-03` | SGS-14, SGS-16 | Trả đúng `on_hand_qty`, `reserved_qty`, `unreserved_qty` không dùng `sudo()`; trùng SKU (`SKU-DUP`) tự hỏi lại người dùng. |
| **SGS-20** | T2 | `EPIC-AI` | Xây giao diện Chat UI OWL trong Odoo Backend, lịch sử chat & Confirmation Card (Xác nhận/Hủy) | Lê Trí Kiệt | 9h (3) | `FR-AI-001`, `MVP-01`, `MVP-05` | SGS-13, SGS-18 | Mở được chat ngay trong Odoo Backend; hiển thị nút Xác nhận/Hủy, khóa nút chống bấm đúp, hiện link mở phiếu `draft`. |
| **SGS-21** | T2 | `EPIC-AI` | Tích hợp end-to-end Controller Chat ↔ `AIAdapter` ↔ 3 Tools, xử lý fallback & nghiệm thu MVP | Lê Duy Khánh | 9h (3) | `FR-AI-001..004`, `MVP-09`, `NFR-03`, `NFR-04` | SGS-18, SGS-19, SGS-20 | Luồng hỏi tồn & tạo phiếu nháp chạy mượt; AI lỗi không làm hỏng dữ liệu Odoo và không lộ traceback. |
| **SGS-22** | T2 | `EPIC-QA` | Thực thi trọn bộ 12 ca kiểm thử MVP (`TC-SGS-001..012`) & `POC-02` concurrency test | Quỳnh Vương Thanh Nhã | 9h (3) | `TC-SGS-001..012`, `NFR-01..03` | SGS-21 | Pass 100% `TC-SGS-001..012` có log/ảnh bằng chứng; cập nhật `POC-02`; chốt qua mốc **M1**. |

### Sprint 2 — Tuần 3–4 (Session 9–12): Multi-Warehouse, Purchase, Sales & FIFO/AVCO

| Jira Key | Tuần | Epic | Tên Task (Summary) | Assignee | Giờ (SP) | Truy vết SRS / MVP | Phụ thuộc | Tiêu chí Hoàn thành (Acceptance Criteria / DoD) |
| :--- | :-: | :--- | :--- | :--- | :-: | :--- | :--- | :--- |
| **SGS-23** | T3 | `EPIC-WH` | Nâng cấp phụ thuộc Phase 2 (`purchase`, `sale_management`, `stock_account`) & cấu hình 3 kho + `Transit` | Lê Trí Kiệt | 9h (3) | `FR-WH-001`, `NFR-05` | SGS-22 | Cấu hình sạch `WH-CENTRAL`, `WH-HN`, `WH-HCM` + `Transit` và tuyến điều chuyển nội bộ 2 chặng. |
| **SGS-24** | T3 | `EPIC-PURCHASE` | Triển khai luồng Mua hàng đầu vào: NCC, bảng giá, Lead Time, `RFQ/PO` về `WH-CENTRAL` & `Backorder` | Lê Duy Khánh | 9h (3) | `FR-PUR-001`, `FR-PUR-002` | SGS-23 | Confirm PO sinh phiếu nhập kho gắn chứng từ gốc; nhập thiếu tự tách Backorder hoặc đóng phần thiếu chuẩn. |
| **SGS-25** | T3 | `EPIC-SALES` | Triển khai luồng Phân phối đa kho (`Sales`): chọn kho vùng, hiển thị tồn khả dụng, giữ chỗ & chặn xuất âm | Đỗ Mạnh Quang | 9h (3) | `FR-SAL-001`, `FR-SAL-002` | SGS-23 | Confirm SO tự giữ chỗ `Reserved`; chặn `Validate` vượt tồn khả dụng; hủy SO giải phóng `Reserved`. |
| **SGS-26** | T3 | `EPIC-VALUATION` | Thực thi `POC-04` trên Odoo 19 (kiểm chứng `stock_account` FIFO/AVCO & `stock.move.line` Barcode) | Trần Vũ Giang Anh | 9h (3) | `FR-VAL-001`, `FR-BAR-001` | SGS-23 | Ghi nhận đầy đủ tên model/field thực tế của Odoo 19 vào `odoo_research.md` và `feasibility_poc.md`. |
| **SGS-27** | T3 | `EPIC-QA` | Thiết kế & chạy test tích hợp 3 kho + `Transit`, `Purchase` (`TC-PUR-01..03`) & `Sales` (`TC-SAL-01..03`) | Quỳnh Vương Thanh Nhã | 9h (3) | `FR-PUR-001..002`, `FR-SAL-001..002` | SGS-24, SGS-25 | Pass toàn bộ test PO→Receipt (đủ/Backorder) và SO→Delivery (giữ chỗ/chặn xuất âm/hủy đơn). |
| **SGS-28** | T4 | `EPIC-AUTH` | Triển khai phân quyền đầy đủ 5 vai trò & nhóm `group_sgs_cost_viewer` ẩn giá vốn với Kho/Sales | Đỗ Mạnh Quang | 9h (3) | `FR-AUTH-003`, `NFR-03` | SGS-23 | `ROLE-WH-STAFF` và `ROLE-SALES` không thấy giá vốn nhập trên UI lẫn API/ORM; `SCM Manager` & `Purchase` xem được. |
| **SGS-29** | T4 | `EPIC-VALUATION` | Cấu hình & cài đặt định giá tồn kho song song **FIFO** và **AVCO** theo `product.category` | Trần Vũ Giang Anh | 9h (3) | `FR-VAL-001` | SGS-26, SGS-24, SGS-25 | Nhập 2 lô khác giá và xuất bán ghi nhận chính xác lớp giá trị & COGS theo cả FIFO và AVCO trong cùng DB. |
| **SGS-30** | T4 | `EPIC-VALUATION` | Triển khai quy trình Kiểm kê có phê duyệt: khóa `Apply` chỉ cho `SCM Manager` & bắt buộc lý do chênh lệch | Lê Duy Khánh | 9h (3) | `FR-VAL-002` | SGS-28, SGS-29 | Nhân viên kho không thể `Apply` kiểm kê; báo cáo đối chiếu khớp `(Số lượng × Đơn giá lớp)`. |
| **SGS-31** | T4 | `EPIC-WH` | Xây dựng bộ dữ liệu demo B2B đầy đủ (NCC, Siêu thị/TMĐT, SKU FIFO/AVCO, tồn 3 kho) & script reset/upgrade | Lê Trí Kiệt | 9h (3) | `FR-PROD-001`, `FR-WH-001`, `NFR-05` | SGS-29 | Nạp sạch dữ liệu demo bằng 1 lệnh; chạy nâng cấp `-u sgs` không lỗi dữ liệu hay xung đột XML ID. |
| **SGS-32** | T4 | `EPIC-QA` | Thực thi bộ test định giá `TC-VAL-01..04` (đối chiếu tay COGS FIFO vs AVCO) & test phân quyền 5 vai trò | Quỳnh Vương Thanh Nhã | 9h (3) | `FR-VAL-001..002`, `FR-AUTH-003` | SGS-28, SGS-29, SGS-30 | 100% số liệu FIFO/AVCO khớp tính tay; xác nhận pass Mốc **M2**. |

### Sprint 3 — Tuần 5–6 (Session 13–16): Custom Barcode Community, Smart Reorder 2 Tầng & AI Phase 2

| Jira Key | Tuần | Epic | Tên Task (Summary) | Assignee | Giờ (SP) | Truy vết SRS / MVP | Phụ thuộc | Tiêu chí Hoàn thành (Acceptance Criteria / DoD) |
| :--- | :-: | :--- | :--- | :--- | :-: | :--- | :--- | :--- |
| **SGS-33** | T5 | `EPIC-BARCODE` | Xây giao diện Custom Barcode Scanner OWL (USB HID + Camera Web) với thanh tiến độ `Done/Demand` | Lê Trí Kiệt | 9h (3) | `FR-BAR-001`, `NFR-04` | SGS-26 | Hoạt động trên Odoo 19 Community không cần Enterprise; quét mã phản hồi `<= 2s`, hiển thị rõ trạng thái từng dòng. |
| **SGS-34** | T5 | `EPIC-BARCODE` | Xây backend Controller/Service quét Barcode cho Nhập, Xuất, Điều chuyển, Kiểm kê (chặn sai SKU/vượt Demand) | Đỗ Mạnh Quang | 9h (3) | `FR-BAR-002`, `NFR-01` | SGS-26, SGS-33 | Quét đúng mã tăng `+1` trên `stock.move.line`; quét sai SKU hoặc vượt `Demand` bị chặn và báo lỗi tức thì. |
| **SGS-35** | T5 | `EPIC-REORDER` | Cài đặt `Smart Reordering Rules` 2 tầng (`sgs.reorder.service`): ưu tiên Điều chuyển từ `WH-CENTRAL` trước `RFQ` | Trần Vũ Giang Anh | 9h (3) | `FR-REO-001`, `FR-REO-002` | SGS-23, SGS-24 | Tính theo `Forecasted Qty` (không đặt trùng `Incoming`); `WH-CENTRAL` dư → tạo nháp Transfer; thiếu → tạo nháp RFQ. |
| **SGS-36** | T5 | `EPIC-REORDER` | Xây dựng gợi ý điều chỉnh `Min/Max` (`sgs.reorder.suggestion`) theo sức bán 7–30 ngày + Lead Time có duyệt | Lê Duy Khánh | 9h (3) | `FR-REO-003` | SGS-35 | Hiển thị `Min/Max` hiện tại vs gợi ý kèm giải thích công thức; chỉ cập nhật `orderpoint` khi `SCM Manager` duyệt. |
| **SGS-37** | T5 | `EPIC-QA` | Thực thi kiểm thử Barcode (`TC-BAR-01..04`) & Smart Reorder 2 tầng (`TC-REO-01..03`) | Quỳnh Vương Thanh Nhã | 9h (3) | `FR-BAR-001..002`, `FR-REO-001..003` | SGS-34, SGS-35, SGS-36 | Pass 100% ca test quét Barcode 4 nghiệp vụ và ca test ưu tiên Tầng 1/Tầng 2 Reordering. |
| **SGS-38** | T6 | `EPIC-AI` | Mở rộng 3 AI Tools Phase 2 (`get_low_stock_alerts`, `get_valuation_summary`, `prepare_rfq_draft`) theo `env.user` | Trần Vũ Giang Anh | 9h (3) | `FR-AI-005`, `FR-AUTH-003` | SGS-29, SGS-35 | AI trả lời đúng cảnh báo thiếu hàng, giá vốn (chỉ Manager/Purchase) và tạo đề xuất nháp `RFQ` chờ Confirm. |
| **SGS-39** | T6 | `EPIC-AI` | Tích hợp Confirm/Cancel cho nháp `RFQ` trên Chat UI & rà soát bảo mật toàn diện (Prompt Injection, ACL) | Đỗ Mạnh Quang | 9h (3) | `FR-AI-005`, `NFR-01..03` | SGS-38 | Confirm tạo đúng 1 `purchase.order` nháp; chặn 100% thử nghiệm Prompt Injection và truy cập trái phép giá vốn. |
| **SGS-40** | T6 | `EPIC-INFRA` | Đóng gói hoàn chỉnh addon `odoo_addons/sgs`, kiểm tra cài mới/upgrade trên DB trắng & viết `Installation/Deployment Guide` | Lê Trí Kiệt | 9h (3) | `NFR-05`, `OFF-01` | SGS-39 | Tài liệu hướng dẫn cài đặt & cấu hình chạy chuẩn trên máy mới; không phụ thuộc thao tác thủ công ngoài doc. |
| **SGS-41** | T6 | `EPIC-DELIVERY` | Rà soát tích hợp 6 Use Cases (`UC-SGS-001..006`), đối chiếu RTM với `srs.md` & viết `User Guide` 5 vai trò | Lê Duy Khánh | 9h (3) | `UC-SGS-001..006`, `OFF-06` | SGS-39 | Toàn bộ 6 Use Cases khớp SRS; `User Guide` có hướng dẫn rõ cho từng vai trò (`Admin`, `SCM`, `Purchase`, `Sales`, `WH`). |
| **SGS-42** | T6 | `EPIC-QA` | Kiểm thử bảo mật AI Phase 2 (chặn Kho/Sales hỏi giá vốn), đo hiệu năng (`<= 2s` / `<= 8s`) & tổng hợp bug | Quỳnh Vương Thanh Nhã | 9h (3) | `FR-AI-005`, `NFR-03`, `NFR-04` | SGS-38, SGS-39 | Ghi nhận log đo thời gian phản hồi, kết quả kiểm thử bảo mật và danh sách bug ưu tiên cho Sprint 4; chốt Mốc **M3**. |

### Sprint 4 — Tuần 7 (Session 17–19): Verification, Delivery Docs & Live Demo Day

| Jira Key | Tuần | Epic | Tên Task (Summary) | Assignee | Giờ (SP) | Truy vết SRS / MVP | Phụ thuộc | Tiêu chí Hoàn thành (Acceptance Criteria / DoD) |
| :--- | :-: | :--- | :--- | :--- | :-: | :--- | :--- | :--- |
| **SGS-43** | T7 | `EPIC-DELIVERY` | Fix bug Critical/High (Architecture, Security, Concurrency), cập nhật `architecture.md` & chuẩn bị giải thích backend | Đỗ Mạnh Quang | 9h (3) | `OFF-02`, `OFF-06` | SGS-42 | 0 lỗi mở ở lớp kiến trúc/bảo mật; `architecture.md` khớp 100% mã nguồn thực tế. |
| **SGS-44** | T7 | `EPIC-DELIVERY` | Fix bug AI/FIFO-AVCO/Smart Reorder, hoàn thiện báo cáo latency/fallback Gemini-Grok & chuẩn bị giải thích AI | Trần Vũ Giang Anh | 9h (3) | `OFF-04`, `OFF-06` | SGS-42 | 0 lỗi mở ở lớp AI/Valuation/Reorder; có bảng số liệu thực nghiệm Gemini vs Grok. |
| **SGS-45** | T7 | `EPIC-DELIVERY` | Fix bug UI Chat/Barcode, kiểm tra sạch secrets trên Git, đóng tag `v1.0.0`, viết `Release Notes` & `Known Issues` | Lê Trí Kiệt | 9h (3) | `OFF-01`, `OFF-05`, `OFF-06` | SGS-42 | Repo sạch tuyệt đối không có `.env`/API Key; tag `v1.0.0` cài sạch không lỗi; có `Release Notes` & `Known Issues`. |
| **SGS-46** | T7 | `EPIC-QA` | Chạy Full Regression Test trên bản `v1.0.0` (MVP + Phase 2) & hoàn thiện `Test Report` có bằng chứng | Quỳnh Vương Thanh Nhã | 9h (3) | `OFF-06`, Toàn bộ `TC-*` | SGS-43, SGS-44, SGS-45 | `Test Report` đầy đủ kết quả pass/fail, ảnh/log đối chiếu và xác nhận 0 lỗi Critical/High. |
| **SGS-47** | T7 | `EPIC-DELIVERY` | Hoàn thiện Báo cáo cuối khóa, kịch bản Live Demo 5 vai trò & điều phối diễn tập bảo vệ trước Mentor | Lê Duy Khánh | 9h (3) | `OFF-06` | SGS-43..SGS-46 | Hoàn tất báo cáo chi tiết + slide demo; cả 5 thành viên chạy thử mượt kịch bản demo và trả lời tốt câu hỏi kỹ thuật. |

---

## 5. Hướng dẫn Import nhanh lên Jira
1. Mở project **SGS** trên Jira → **Project Settings** → **External System Import** → chọn **CSV**.
2. Chọn file [jira_backlog_sgs.csv](./jira_backlog_sgs.csv) (UTF-8).
3. Ánh xạ (Map) các cột `Issue Type`, `Summary`, `Epic Name`, `Sprint`, `Assignee`, `Priority`, `Story Points`, `Original Estimate`, `Labels`, `Description`.
4. Khởi tạo 4 Sprint (`SGS Sprint 1` .. `SGS Sprint 4`) tương ứng Tuần 1–2, Tuần 3–4, Tuần 5–6, Tuần 7 và bắt đầu chạy Sprint 1 ngay từ **Session 5**.
