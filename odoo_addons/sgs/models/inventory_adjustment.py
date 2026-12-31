from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class StockQuant(models.Model):
    """Require SCM Manager approval and a mandatory discrepancy reason on inventory apply (SGS-30)."""

    _inherit = "stock.quant"

    sgs_adjustment_reason = fields.Char(
        string="Lý do điều chỉnh kiểm kê",
        copy=False,
    )

    @api.model
    def _get_inventory_fields_write(self):
        return super()._get_inventory_fields_write() + ["sgs_adjustment_reason"]

    def _sgs_check_inventory_apply_access(self):
        if self.env.su:
            return
        if not self.env.user.has_group("sgs.group_sgs_scm_manager"):
            raise AccessError(
                self.env._("Chỉ Quản lý SCM (SCM Manager) mới được phê duyệt (Apply) điều chỉnh kiểm kê.")
            )

    def _sgs_resolve_adjustment_reason(self, quant):
        row_reason = (quant.sgs_adjustment_reason or "").strip()
        if row_reason:
            return row_reason
        ctx_reason = self.env.context.get("inventory_name")
        if isinstance(ctx_reason, str):
            return ctx_reason.strip()
        return ""

    def _sgs_check_inventory_apply_reason(self):
        if self.env.su:
            return
        for quant in self:
            diff = quant.inventory_quantity - quant.quantity
            uom = quant.product_uom_id or quant.product_id.uom_id
            has_diff = (uom.compare(diff, 0.0) != 0) if uom else (diff != 0.0)
            if has_diff and not self._sgs_resolve_adjustment_reason(quant):
                raise ValidationError(
                    self.env._("Vui lòng nhập lý do chênh lệch kiểm kê trước khi phê duyệt (Apply).")
                )

    def _get_inventory_move_values(
        self, qty, location_id, location_dest_id, package_id=False, package_dest_id=False
    ):
        res = super()._get_inventory_move_values(
            qty,
            location_id,
            location_dest_id,
            package_id=package_id,
            package_dest_id=package_dest_id,
        )
        reason = self._sgs_resolve_adjustment_reason(self)
        if reason:
            res["inventory_name"] = reason
        return res

    def _set_inventory_quantity(self):
        if not self._is_inventory_mode():
            return
        if any(quant.quantity != quant.inventory_quantity_auto_apply for quant in self):
            self._sgs_check_inventory_apply_access()
        return super()._set_inventory_quantity()

    def action_apply_all(self):
        self._sgs_check_inventory_apply_access()
        return super().action_apply_all()

    def action_apply_inventory(self, date=None):
        self._sgs_check_inventory_apply_access()
        self._sgs_check_inventory_apply_reason()
        return super().action_apply_inventory(date=date)

    def _apply_inventory(self, date=None):
        self._sgs_check_inventory_apply_access()
        self._sgs_check_inventory_apply_reason()
        return super()._apply_inventory(date=date)

    def action_clear_inventory_quantity(self):
        result = super().action_clear_inventory_quantity()
        self.sgs_adjustment_reason = False
        return result


class StockInventoryAdjustmentName(models.TransientModel):
    """Remove generic default reason and enforce SCM Manager approval on bulk inventory apply."""

    _inherit = "stock.inventory.adjustment.name"

    inventory_adjustment_name = fields.Char(
        default=False,
        string="Lý do chênh lệch kiểm kê",
    )

    def _get_quants_context(self):
        ctx = super()._get_quants_context()
        reason = (self.inventory_adjustment_name or "").strip()
        ctx["inventory_name"] = reason or False
        return ctx

    def action_apply(self):
        self.env["stock.quant"]._sgs_check_inventory_apply_access()
        quants = self.quant_ids.filtered("inventory_quantity_set")
        reason = (self.inventory_adjustment_name or "").strip()
        quants.with_context(inventory_name=reason or False)._sgs_check_inventory_apply_reason()
        return super().action_apply()
