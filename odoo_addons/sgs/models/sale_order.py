"""FR-SAL-001: physical stock for the delivery warehouse, in the sale unit."""
from math import isfinite

from odoo import api, fields, models
from odoo.exceptions import ValidationError

from ..services.inventory_service import stock_totals


class SaleOrderLine(models.Model):
    """Inform sales staff without creating reservations until confirmation."""

    _inherit = "sale.order.line"

    sgs_on_hand = fields.Float(string="Thực tế", compute="_compute_sgs_stock", digits="Product Unit")
    sgs_reserved = fields.Float(string="Đã giữ", compute="_compute_sgs_stock", digits="Product Unit")
    sgs_available = fields.Float(string="Khả dụng", compute="_compute_sgs_stock", digits="Product Unit")

    @api.depends("order_id.warehouse_id", "warehouse_id", "product_id", "product_uom_id",
                 "product_id.stock_quant_ids.quantity", "product_id.stock_quant_ids.reserved_quantity")
    @api.depends_context("uid", "company")
    def _compute_sgs_stock(self):
        for line in self:
            line.sgs_on_hand = line.sgs_reserved = line.sgs_available = 0.0
        stock_lines = self.filtered(lambda l: l.product_id.is_storable and l.warehouse_id and l.product_uom_id)
        for warehouse, lines in stock_lines.grouped("warehouse_id").items():
            totals = stock_totals(self.env, warehouse, lines.product_id)
            for line in lines:
                on_hand, held = totals.get(line.product_id.id, (0, 0))
                convert = line.product_id.uom_id._compute_quantity
                line.sgs_on_hand = convert(on_hand, line.product_uom_id, round=False)
                line.sgs_reserved = convert(held, line.product_uom_id, round=False)
                line.sgs_available = convert(on_hand - held, line.product_uom_id, round=False)


class SaleOrder(models.Model):
    """Check the selected warehouse before Odoo launches procurement."""

    _inherit = "sale.order"

    def _action_confirm(self):
        for order in self:
            lines = order.order_line.filtered(lambda line: line.product_id.is_storable)
            if not lines:
                continue
            wh = order.warehouse_id
            wh.check_access("read")
            if not wh or not wh.active or wh.company_id != order.company_id or wh.company_id != self.env.company:
                raise ValidationError(self.env._("Hãy chọn kho đang hoạt động của công ty hiện tại."))
            for line in lines:
                if not isfinite(line.product_uom_qty) or line.product_uom_id.compare(line.product_uom_qty, 0) <= 0:
                    raise ValidationError(self.env._("Số lượng hàng bán phải lớn hơn 0."))
        return super()._action_confirm()
