from odoo import api, models
from odoo.exceptions import ValidationError


class ProductSupplierinfo(models.Model):
    """Enforce non-negative vendor pricing, minimum quantity and lead time."""

    _inherit = "product.supplierinfo"

    @api.constrains("price", "min_qty", "delay", "date_start", "date_end")
    def _check_sgs_purchase_terms(self):
        for info in self:
            if info.price < 0:
                raise ValidationError(self.env._("Đơn giá nhập nhà cung cấp không được âm."))
            if info.min_qty < 0:
                raise ValidationError(self.env._("Số lượng đặt tối thiểu không được âm."))
            if info.delay < 0:
                raise ValidationError(self.env._("Thời gian giao hàng (Lead Time) không được âm."))
            if info.date_start and info.date_end and info.date_end < info.date_start:
                raise ValidationError(
                    self.env._("Ngày kết thúc bảng giá nhà cung cấp phải sau hoặc bằng ngày bắt đầu.")
                )


class PurchaseOrder(models.Model):
    """Default inbound receipts to WH-CENTRAL and validate lines before confirmation."""

    _inherit = "purchase.order"

    @api.model
    def _get_picking_type(self, company_id):
        central_ref = self.env.ref("sgs.warehouse_wh_central", raise_if_not_found=False)
        if central_ref:
            picking_type = self.env["stock.picking.type"].search(
                [
                    ("code", "=", "incoming"),
                    ("warehouse_id", "=", central_ref.id),
                    ("warehouse_id.active", "=", True),
                    ("warehouse_id.company_id", "=", company_id),
                    ("active", "=", True),
                ],
                limit=1,
            )
            if picking_type:
                return picking_type
        return super()._get_picking_type(company_id)

    def _confirmation_error_message(self):
        error = super()._confirmation_error_message()
        if error:
            return error

        lines = self.order_line.filtered(lambda line: not line.display_type and not line.is_downpayment)
        if not lines:
            return self.env._("Vui lòng thêm ít nhất một dòng sản phẩm trước khi xác nhận đơn mua hàng.")

        for line in lines:
            uom = line.product_uom_id or line.product_id.uom_id
            if (uom and uom.compare(line.product_qty, 0.0) <= 0) or (not uom and line.product_qty <= 0):
                return self.env._("Số lượng đặt mua trên mỗi dòng sản phẩm phải lớn hơn 0.")

        return False
