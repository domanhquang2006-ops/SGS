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
        if strict or not self.picking_id.sgs_wait_full:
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
            for move in picking.move_ids.filtered(lambda m: m.state not in ("cancel", "done")):
                if move.product_uom.compare(move.quantity, move.product_uom_qty) != 0:
                    raise UserError(self.env._("Cần giữ đủ và xuất đúng số lượng yêu cầu."))
                for line in move.move_line_ids:
                    if line.owner_id or line.location_id.usage != "internal":
                        raise UserError(self.env._("Chỉ được chuyển hàng nội bộ thuộc công ty."))
                    key = (line.product_id, line.location_id, line.lot_id, line.package_id)
                    required[key] += line.quantity_product_uom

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

    def button_validate(self):
        """Block partial and forced transfers before standard validation or backorders."""
        transfers = self.filtered(lambda p: p.sgs_wait_full and p.state not in ("done", "cancel"))
        if transfers:
            transfers._sgs_check_full_stock()
        return super().button_validate()
