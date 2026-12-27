# SGS — Nghiên cứu Kỹ thuật Odoo 19 Community (Odoo Technical Research)

> **Owner:** Trần Vũ Giang Anh — Technical Research & AI/Odoo Co-Dev (Main) *(phối hợp Đỗ Mạnh Quang & Lê Trí Kiệt)*  
> **Chuẩn tham chiếu:** Bộ hướng dẫn D3 (Slide 12 & Slide 28) · Nối tiếp phần đã kiểm chứng trực tiếp trên mã nguồn Odoo 19 tại **Mục 19** của [architecture.md](./architecture.md).

---

## 1. Tổng quan Phiên bản & Phụ thuộc Module (`__manifest__.py`)
* **Phiên bản mục tiêu:** Odoo `19.0` Community (`LGPL-3`), Python `3.12`, PostgreSQL `15+`.
* **Nguyên tắc không phụ thuộc Enterprise:** Tuyệt đối **không** khai báo các module trả phí như `stock_barcode` hay `account_accountant`.
* **Phụ thuộc theo giai đoạn:**
  * **Phase 1 (MVP):** `depends = ['base', 'web', 'stock']`
  * **Phase 2 (Full SCM):** mở rộng `depends = ['base', 'web', 'stock', 'purchase', 'sale_management', 'stock_account']`

---

## 2. Phần đã được Xác minh cho Phase 1 (MVP) trên Source `odoo/odoo@19.0`
Mục 19 của [architecture.md](./architecture.md) đã kiểm chứng trực tiếp trên commit `b2d91ae393ddf57ebb0acc9e6062cf581a35c983` của nhánh `19.0` (module `stock`):

| Hạng mục | Kết quả kiểm chứng trên Odoo 19 Community | Ảnh hưởng tới thiết kế `sgs` |
| :--- | :--- | :--- |
| **Khai báo sản phẩm lưu kho** | Dùng `type = 'consu'` + `is_storable = True` trên `product.template` / `product.product` (Odoo 19 đã bỏ `type = 'product'`). | Seed data và filter tìm sản phẩm trong `find_products` bắt buộc lọc `is_storable = True`. |
| **Truy vấn tồn kho an toàn** | Số liệu đọc từ `stock.quant` (`quantity`, `reserved_quantity`, `available_quantity`, `owner_id = False`) trong cây `lot_stock_id` (`location_id child_of lot_stock_id`). | **Cấm** gọi `stock.quant._get_available_quantity()` trực tiếp trong AI tool vì hàm lõi dùng `self.sudo()`. Phải dùng ORM `_read_group()` dưới `request.env.user`. |
| **Tạo phiếu điều chuyển nháp** | `stock.picking.create()` tự gọi `_autoconfirm_picking()` nếu có `quantity` thực hiện, `move_line_ids` hoặc `additional=True`. | Chỉ truyền `picking_type_id`, `location_id`, `location_dest_id`, `move_ids` với `product_uom_qty`; **kiểm tra bắt buộc `picking.state == 'draft'`** ngay sau `create()`. |
| **Giới hạn quyền theo kho** | `stock_security.xml` chuẩn chỉ tách theo công ty (`company_id`), chưa có sẵn danh sách kho được phép theo từng `res.users`. | `sgs` tự định nghĩa trường/bảng cấu hình `allowed_warehouse_ids` theo user và kiểm tra quyền server-side trước mọi lệnh đọc/ghi. |

---

## 3. Nghiên cứu Chi tiết & Điểm cần Xác minh cho Phase 2 (Full SCM)
Trước khi bước vào Sprint 2 (Tuần 3 / Session 9), nhóm thực hiện đối chiếu trực tiếp trên môi trường Docker Odoo 19 Community (gắn với `POC-04` trong [feasibility_poc.md](./feasibility_poc.md)):

| Hạng mục Phase 2 | Module & Model liên quan | Field / Method trọng tâm cần kiểm chứng | Extension Point của `sgs` | Trạng thái |
| :--- | :--- | :--- | :--- | :--- |
| **Đa kho & Transit** | `stock.warehouse`, `stock.location`, `stock.route` | Odoo 19 tạo tuyến từ `resupply_wh_ids` qua `create_resupply_routes()`. Hai kho cùng công ty dùng `internal_transit_location_id`. | Chọn `resupply_route_ids` theo kho cung ứng và chạy `product.replenish.launch_replenishment()` để tạo hai chặng. | SGS-23 · Đã đối chiếu `stock/models/stock_warehouse.py` và `stock/wizard/product_replenish.py`. |
| **Mua hàng (Purchase)** | `purchase.order`, `purchase.order.line`, `product.supplierinfo` | `partner_id`, `picking_type_id`, `order_line`, `button_confirm()` sinh `stock.picking` (`incoming`). | Kế thừa/tích hợp tool AI tạo nháp `RFQ` (`state = 'draft'`), tuyệt đối không tự gọi `button_confirm()`. | Cần verify S7 |
| **Phân phối (Sales)** | `sale.order`, `sale.order.line` | `warehouse_id` trên `sale.order` chọn kho vùng (`WH-HN`/`WH-HCM`); `action_confirm()` giữ chỗ `Reserved`. | Thêm cảnh báo tồn khả dụng tại kho đã chọn trước khi Confirm; chặn Validate xuất âm. | Cần verify S7 |
| **Custom Barcode Community** | `product.product`, `stock.picking`, `stock.move`, `stock.move.line` | Xác minh field cập nhật số lượng thực hiện (`quantity` / `picked`) trên `stock.move.line` trong Odoo 19; gọi `button_validate()` qua chuẩn ORM. | Màn hình OWL JS (`static/src/barcode/`) nghe sự kiện USB HID (bàn phím kết thúc bằng Enter) + Camera Web (`BarcodeDetector` / `html5-qrcode`). | Cần verify S8 |
| **Định giá FIFO / AVCO** | `product.category`, `stock_account`, `stock.move` | Kiểm chứng `property_cost_method` (`fifo`, `average`), `property_valuation`, và model lưu lớp giá vốn trên Odoo 19 (đối chiếu cấu trúc `stock.valuation.layer` hoặc cơ chế mới của Odoo 19). | Cấu hình song song 2 nhóm hàng (`FIFO` & `AVCO`) trong cùng DB; viết unit test đối chiếu tay giá vốn COGS. | Cần verify S8 |
| **Smart Reordering Rules 2 tầng** | `stock.warehouse.orderpoint`, `stock.move` | Kiểm chứng `product_min_qty`, `product_max_qty`, `qty_forecast` và cơ chế scheduler (`_procure_orderpoint_confirm`). | Service Python `sgs.reorder.service` ưu tiên kiểm tra tồn dư `WH-CENTRAL` tạo nháp `Internal Transfer` (Tầng 1) trước khi tạo nháp `RFQ` (Tầng 2); model `sgs.reorder.suggestion` lưu gợi ý Min/Max. | Cần verify S10 |

---

## 4. Chiến lược Phân quyền & Bảo mật Dữ liệu trên Odoo 19 (`security/`)
1. **Nhóm quyền bổ sung trong `sgs`:**
   * `sgs.group_sgs_chat_user`: Mở giao diện chat và gọi các tool đọc tồn trong phạm vi `allowed_warehouse_ids`.
   * `sgs.group_sgs_transfer_approver`: Quyền xác nhận đề xuất `sgs.transfer.proposal` để tạo `stock.picking` nháp (cấp cho `SCM Manager`).
   * `sgs.group_sgs_cost_viewer`: Quyền xem giá vốn nhập (`standard_price` / lớp định giá FIFO-AVCO) — chỉ cấp cho `SCM Manager` và `Purchase Officer`, **chặn hoàn toàn** với `Warehouse Staff` và `Sales Staff`.
2. **Kiểm kê có kiểm soát (`FR-VAL-002`):**
   * `Warehouse Staff` chỉ được nhập `inventory_quantity` (qua quét Barcode đếm kiểm kê).
   * Nút `Apply` (`action_apply_inventory`) chỉ khả dụng cho `SCM Manager` kèm trường lý do kiểm kê bắt buộc (`sgs_adjustment_reason`).
3. **Toàn vẹn dữ liệu:** Không tạo bảng sao song song cho sản phẩm hay tồn kho; mọi truy vấn đi qua Odoo ORM chuẩn.
