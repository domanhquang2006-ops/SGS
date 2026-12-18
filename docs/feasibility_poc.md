# SGS — Thử nghiệm Tính khả thi & POC (Technical Feasibility & POC)

> **Owner:** Role 3 — Technical Research *(xem [README.md](../README.md))*  
> **Chuẩn tham chiếu:** Slide 14 · Phục vụ trực tiếp 6 điểm cần xác minh tại mục 18.11 của [architecture.md](./architecture.md) và các điểm mở rộng Phase 2.  
> **Nguyên tắc:** Không đánh dấu bất kỳ giả định nào là "Đã xác nhận" khi chưa có bằng chứng chạy thực tế trên môi trường `sgs`.

---

## POC-01: Cài đặt Module `sgs`, Phân quyền Theo Kho & Đọc Tồn Thực tế (`MVP`)
* **01 · Question:** Một module tối giản `odoo_addons/sgs` có cài đặt sạch trên Odoo 19 Community và giới hạn nhân viên Kho A chỉ đọc được `on_hand_qty`, `reserved_qty`, `unreserved_qty` tại Kho A (bị chặn khi hỏi Kho B) bằng `request.env.user` (không `sudo()`) được không?
* **02 · Hypothesis:** Thực hiện được bằng cách kết hợp bảng cấu hình kho được phép theo user trên `sgs` và truy vấn `_read_group()` trên `stock.quant` (`owner_id = False`, phạm vi cây `lot_stock_id`).
* **03 · Experiment:** Dựng môi trường Odoo 19 Community thử nghiệm với 2 kho (`WH-A`, `WH-B`), 2 tài khoản (`sgs_qa_staff_a`, `sgs_qa_manager_a`), chạy test truy vấn ORM và đối chiếu tổng tồn.
* **04 · Evidence:** C.1 cài mới và nâng cấp đạt 14/14 bài Python mỗi lượt. Tra cứu `SKU-B-01` trên Chrome trả số liệu tách theo hai kho được cấp. Xem [kết quả mục 13.1](tester.md).
* **05 · Decision:** Có bằng chứng cài đặt và đọc tồn. Còn đối chiếu bộ tài khoản, dữ liệu một kho và các ca `TC-SGS-001`, `TC-SGS-002`, `TC-SGS-006` theo đúng kịch bản trước khi kết luận POC-01.

---

## POC-02: Tạo Phiếu Nháp `stock.picking` An toàn & Chống Xác nhận Trùng (`MVP`)
* **01 · Question:** Khi gọi `stock.picking.create()` với `picking_type_id`, `location_id`, `location_dest_id` và `move_ids` (không truyền `quantity`, `additional=True`), phiếu có giữ nguyên `state == 'draft'` (không tự kích hoạt `_autoconfirm_picking()`) và cơ chế khóa đề xuất `sgs.transfer.proposal` có ngăn được tạo 2 phiếu khi gửi 2 request song song không?
* **02 · Hypothesis:** Kiểm tra `state == 'draft'` sau `create()` và sử dụng khóa bản ghi (`SELECT ... FOR UPDATE` hoặc ràng buộc duy nhất kết hợp chuyển trạng thái nguyên tử trong transaction) sẽ bảo đảm tối đa 1 phiếu nháp cho mỗi đề xuất.
* **03 · Experiment:** Viết `TransactionCase` trong `sgs/tests/` chạy tạo phiếu nháp, kiểm tra tồn & giữ chỗ không đổi, và mô phỏng gửi 2 request confirm đồng thời.
* **04 · Evidence:** *Chưa thực thi — Chờ kết quả chạy test trên môi trường Odoo 19 Community.*
* **05 · Decision:** *Đang chờ bằng chứng thực tế.*

---

## POC-03: Gemini / Grok Tool Calling & Fallback khi Gián đoạn API (`MVP`)
* **01 · Question:** Google Gemini (`gemini-2.5-flash` Free Tier) và xAI Grok có nhận diện đúng ý định tiếng Việt để gọi `find_products`, `get_stock_summary`, `prepare_transfer_draft`, hỏi lại khi trùng SKU và giữ nguyên cơ chế fallback khi timeout/lỗi cấu trúc JSON không?
* **02 · Hypothesis:** Gemini trả đúng `function_call` với Tool Schema mô tả rõ ràng; Grok tương thích khi chuyển qua AI Adapter.
* **03 · Experiment:** Chạy bộ test 5 câu hỏi mẫu (1 sản phẩm rõ, 1 từ khóa trùng `SKU-DUP`, 1 yêu cầu chuyển kho, 1 câu thiếu quyền, 1 ca ngắt mạng/key sai) đo latency và kiểm tra fallback.
* **04 · Evidence:** *Chưa thực thi — Chạy bằng API Key cá nhân qua `.env` (không commit key) trước Session 6.*
* **05 · Decision:** *Đang chờ bằng chứng thực tế.*

---

## POC-04: Quét Barcode & Định giá FIFO/AVCO trên Odoo 19 Community (`Phase 2`)
* **01 · Question:** (a) Giao diện OWL/JS quét mã USB HID & Camera Web có cập nhật chính xác dòng `stock.move.line` trên Odoo 19 Community không? (b) Module `stock_account` trên Odoo 19 Community lưu giá vốn `FIFO` và `AVCO` theo cấu trúc model/field nào?
* **02 · Hypothesis:** Có thể cập nhật `stock.move.line` qua controller nội bộ rồi gọi `button_validate()` chuẩn; `stock_account` hỗ trợ cấu hình song song `fifo` và `average` trên `product.category`.
* **03 · Experiment:** Test trực tiếp trên DB thử Odoo 19 với 2 nhóm hàng (`FIFO` và `AVCO`), nhập 2 lô khác giá (`100k` và `120k`), xuất bán 12 đơn vị và kiểm tra các bản ghi định giá được sinh ra.
* **04 · Evidence:** *Chưa thực thi — Triển khai trước khi bắt đầu Phase 2 (Session 7).*
* **05 · Decision:** *Đang chờ bằng chứng thực tế.*

