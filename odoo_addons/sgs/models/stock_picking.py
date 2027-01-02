from collections import defaultdict

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.fields import Domain

from ..services.inventory_service import check_stock_scope


class StockQuant(models.Model):
    """Constrain SGS automatic allocation to the stock locked by this move."""

    _inherit = "stock.quant"

    def _get_gather_domain(self, product_id, location_id, lot_id=None, package_id=None,
                           owner_id=None, strict=False):
        domain = super()._get_gather_domain(
            product_id, location_id, lot_id, package_id, owner_id, strict,
        )
        locked = self.env.context.get("sgs_reservation_quant_ids")
        if not strict and locked is not None:
            domain &= Domain("id", "in", locked)
        return domain


class StockMove(models.Model):
    """Reserve through Odoo only after acquiring the source stock for SGS."""

    _inherit = "stock.move"

    def _update_reserved_quantity(self, need, location_id, lot_id=None, package_id=None,
                                  owner_id=None, strict=True):
        sale_delivery = self.sale_line_id and self.picking_type_id.code == "outgoing"
        if strict or not (self.picking_id.sgs_wait_full or sale_delivery):
            return super()._update_reserved_quantity(
                need, location_id, lot_id, package_id, owner_id, strict,
            )
        check_stock_scope(self.env)
        quants = self.env["stock.quant"].search([
            ("product_id", "=", self.product_id.id), ("company_id", "=", self.company_id.id),
            ("location_id", "child_of", location_id.id), ("location_id.active", "=", True),
            ("location_id.usage", "=", "internal"), ("owner_id", "=", False),
        ])
        # Odoo can split a reserved quant when a competing transaction holds
        # its lock. Avoid allocating the same physical stock in both requests.
        locked = quants.try_lock_for_update(allow_referencing=True)
        if not locked or len(locked) != len(quants):
            return 0.0
        locked.invalidate_recordset(["quantity", "reserved_quantity"])
        scoped = self.with_context(sgs_reservation_quant_ids=tuple(locked.ids))
        return super(StockMove, scoped)._update_reserved_quantity(
            need, location_id, lot_id, package_id, owner_id, strict,
        )


class StockPicking(models.Model):
    """Require full physical reservations for internal transfers prepared by SGS."""

    _inherit = "stock.picking"

    sgs_wait_full = fields.Boolean(string="SGS: chờ đủ hàng", readonly=True, copy=False)

    def _sgs_check_full_stock(self):
        """Match each source reservation to physical stock before Odoo can complete it."""
        check_stock_scope(self.env)
        required = defaultdict(float)
        for picking in self:
            if picking.state != "assigned":
                raise UserError(self.env._("Hãy xác nhận phiếu và giữ đủ hàng trước khi xuất."))
            # Once scanning starts, Odoo drops every line that was not picked.
            scanning = any(picking.move_line_ids.mapped("picked"))
            for move in picking.move_ids.filtered(lambda m: m.state not in ("cancel", "done")):
                lines = move.move_line_ids.filtered(lambda line: line.picked or not scanning)
                if move.product_id.uom_id.compare(
                        sum(lines.mapped("quantity_product_uom")), move.product_qty) != 0:
                    raise UserError(self.env._("Cần giữ đủ và xuất đúng số lượng yêu cầu."))
                for line in lines:
                    if line.owner_id or line.location_id.usage != "internal":
                        raise UserError(self.env._("Chỉ được chuyển hàng nội bộ thuộc công ty."))
                    key = (line.product_id, line.location_id, line.lot_id, line.package_id)
                    required[key] += line.quantity_product_uom

        self._sgs_check_reservations(required)

    def _sgs_check_sale_stock(self):
        """Allow partial deliveries, but never consume someone else's reservation."""
        check_stock_scope(self.env)
        required = defaultdict(float)
        for picking in self:
            warehouse = picking.picking_type_id.warehouse_id
            warehouse.check_access("read")
            if picking.state == "draft" or picking.company_id != self.env.company:
                raise UserError(self.env._("Xác nhận phiếu xuất tại công ty hiện tại trước khi giao."))
            for move in picking.move_ids.filtered(
                lambda m: m.product_id.is_storable and m.state not in ("cancel", "done")
            ):
                for line in move.move_line_ids:
                    if line.owner_id or line.location_id.usage != "internal" or line.location_id.warehouse_id != warehouse:
                        raise UserError(self.env._("Hàng giao phải thuộc công ty và đúng kho xuất."))
                    key = (line.product_id, line.location_id, line.lot_id, line.package_id)
                    required[key] += line.quantity_product_uom
        self._sgs_check_reservations(required)

    def _sgs_check_reservations(self, required):
        # Include the transfer's own reservation. Subtracting it a second time
        # would reject a fully reserved transfer of the last available units.
        for (product, location, lot, package), quantity in required.items():
            quants = self.env["stock.quant"].search([
                ("product_id", "=", product.id), ("location_id", "=", location.id),
                ("lot_id", "=", lot.id), ("package_id", "=", package.id),
                ("owner_id", "=", False), ("company_id", "=", self.env.company.id),
            ])
            if len(quants.try_lock_for_update()) != len(quants):
                raise UserError(self.env._("Kho đang xử lý giao dịch khác. Hãy kiểm tra lại."))
            quants.invalidate_recordset(["quantity", "reserved_quantity"])
            on_hand = sum(quants.mapped("quantity"))
            held = sum(quants.mapped("reserved_quantity"))
            if product.uom_id.compare(held, quantity) < 0 or product.uom_id.compare(on_hand, held) < 0:
                raise UserError(self.env._("Kho nguồn chưa đủ hàng cho các phiếu đã giữ chỗ."))

    def _action_done(self):
        # Run after the backorder wizard too, in the transaction moving stock.
        deliveries = self.filtered(
            lambda p: p.picking_type_code == "outgoing" and p.state not in ("done", "cancel")
            and (p.sale_id or p.move_ids.sale_line_id)
        )
        if deliveries:
            deliveries._sgs_check_sale_stock()
        return super()._action_done()

    def button_validate(self):
        """Block partial and forced transfers before standard validation or backorders."""
        transfers = self.filtered(lambda p: p.sgs_wait_full and p.state not in ("done", "cancel"))
        if transfers:
            transfers._sgs_check_full_stock()
        return super().button_validate()
