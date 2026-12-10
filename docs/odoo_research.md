# SGS — Nghiên cứu Kỹ thuật Odoo 19 Community (Odoo Technical Research)

> **Owner:** Role 3 — Technical Research *(xem [README.md](../README.md))*  
> **Chuẩn tham chiếu:** Slide 12 & Slide 28 · Bổ sung nối tiếp phần đã kiểm chứng tại **Mục 19** của [architecture.md](./architecture.md).

---

## 1. Phần đã được Xác minh cho Phase 1 (MVP)
Mục 19 của [architecture.md](./architecture.md) đã kiểm chứng trực tiếp trên mã nguồn chính thức `odoo/odoo` nhánh `19.0` (commit `b2d91ae393ddf57ebb0acc9e6062cf581a35c983`) đối với module `stock` (`LGPL-3`):
* Hàng hóa theo dõi tồn sử dụng `type = 'consu'` + `is_storable = True` (không dùng `type = 'product'`).
* Số liệu tồn lấy từ `stock.quant` (`quantity`, `reserved_quantity`, `available_quantity`); không dùng `stock.quant._get_available_quantity()` trực tiếp cho AI vì gọi `self.sudo()`.
* `stock.picking.create()` có gọi `_autoconfirm_picking()` nếu truyền `quantity` hoặc `additional=True`, do đó phải xác minh `state == 'draft'` ngay sau khi tạo phiếu nháp.
* `stock_security.xml` giới hạn theo công ty, chưa có sẵn danh sách kho theo user → `sgs` phải tự xây cơ chế giới hạn kho được phép.

---

## 2. Phần cần Kiểm chứng Tiếp cho Phase 2 (Full SCM)
Trước khi triển khai Phase 2 (Session 7–12), Role 3 tiếp tục đối chiếu trực tiếp trên commit `b2d91ae...` (hoặc môi trường chạy Odoo 19 Community) các module chuẩn `purchase`, `sale_management`, `stock_account`:

| Hạng mục Phase 2 | Module / Model dự kiến | Điểm bắt buộc phải kiểm chứng trên Odoo 19 Community | Trạng thái |
| :--- | :--- | :--- | :--- |
| **Barcode Community** | `product.product`, `stock.move.line` | Kiểm chứng Odoo Community không có `stock_barcode` Enterprise; xác minh tên field cập nhật số lượng đã quét (`quantity` / `picked`) trên `stock.move.line` và gọi `button_validate()` an toàn. | Cần verify trên Odoo 19 |
| **Định giá FIFO / AVCO** | `product.category`, `stock_account` | Xác minh `property_cost_method` (`fifo`, `average`), `property_valuation`, và kiểm tra bảng/model lưu lớp giá trị tồn kho của phiên bản Odoo 19 (có dùng `stock.valuation.layer` hay cơ chế mới). | Cần verify trên Odoo 19 |
| **Mua hàng (Purchase)** | `purchase.order`, `purchase.order.line` | Xác minh trường bắt buộc khi tạo `RFQ` nháp bằng ORM và điều kiện `button_confirm()` sinh `Incoming Shipment` đúng kho đích. | Cần verify trên Odoo 19 |
| **Phân phối (Sales)** | `sale.order`, `sale.order.line` | Xác minh trường `warehouse_id` trên `sale.order` khi chọn kho vùng (`WH-HN` / `WH-HCM`) và cơ chế giữ chỗ khi Confirm. | Cần verify trên Odoo 19 |
| **Reordering Rules** | `stock.warehouse.orderpoint` | Xác minh method scheduler/procurement của `orderpoint` ở Odoo 19 để cài logic 2 tầng (kiểm tra tồn dư `WH-CENTRAL` tạo điều chuyển trước khi sinh `RFQ`). | Cần verify trên Odoo 19 |

---

## 3. Lưu ý Quan trọng về Quyền & Toàn vẹn Dữ liệu
* Nhân viên Kho (`stock.group_stock_user`) và Điều phối Đơn (`sales_team.group_sale_salesman`) phải bị chặn đọc giá vốn nhập (`standard_price` / lớp valuation) thông qua nhóm quyền và record rule trong `odoo_addons/sgs/security/`.
* Không tạo bảng sao sản phẩm, kho hoặc tồn kho ngoài hệ thống chuẩn của Odoo.

