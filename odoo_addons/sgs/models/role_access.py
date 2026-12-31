"""SGS roles supplement the native Sales, Purchase and Inventory ACLs."""
from contextvars import ContextVar

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import AccessError


# Keep native purchasing usable for buyers created before the SGS roles.
_COST = "sgs.group_sgs_cost_viewer"
_BUY = _COST + ",purchase.group_purchase_user"
_DESK = "sgs.group_sgs_sales,sgs.group_sgs_purchase"
# These are private Python execution scopes, never client-provided Odoo context.
_valuing = ContextVar("sgs_valuing", default=False)
_from_order = ContextVar("sgs_from_order", default=False)
_purchase_lines = ContextVar("sgs_purchase_lines", default=None)


def _inside(scope, method, *args, **kwargs):
    token = scope.set(True)
    try:
        return method(*args, **kwargs)
    finally:
        scope.reset(token)


class CostAccess:
    """Allow stock_account to calculate cost during private stock operations."""

    __slots__ = ()

    def _has_field_access(self, field, operation):
        if field.groups in (_COST, _BUY) and _valuing.get():
            return True
        return super()._has_field_access(field, operation)


class StockAccess:
    """Orders may reserve or release goods. Desk users cannot edit stock directly."""

    __slots__ = ()

    def _check_access(self, operation):
        if operation != "read" and not _from_order.get() and self.env.user.has_groups(_DESK):
            return self, lambda: AccessError(self.env._("Bạn chỉ được xem dữ liệu kho."))
        return super()._check_access(operation)

    def write(self, vals):
        """Recheck edited locations as Odoo checks write rules on the old record."""
        result = super().write(vals)
        if ({"location_id", "location_dest_id", "picking_type_id"} & vals.keys()
                and not self.env.su and self.env.user.has_groups("sgs.group_sgs_warehouse,sgs.group_sgs_purchase")):
            self.check_access("write")
        return result


class ProductCostAccess(CostAccess):
    """Remove implicit cost dependencies added by the purchase form postprocessor."""

    __slots__ = ()

    @api.model
    def get_view(self, view_id=None, view_type="form", **options):
        """A hidden seller tab can still inject a request for standard_price."""
        result = super().get_view(view_id, view_type, **options)
        if view_type == "form" and not self._has_field_access(self._fields["standard_price"], "read"):
            arch = etree.fromstring(result["arch"])
            # Remove the label and its row as a unit so taxes and category
            # stay aligned after the protected field was stripped by Odoo.
            for field in arch.xpath(
                "//field[@name='standard_price'] | //label[@for='standard_price']"
                " | //div[@name='standard_price_uom']"
            ):
                field.getparent().remove(field)
            for field in arch.xpath("//field[@name='seller_ids' or @name='variant_seller_ids']"):
                field.set("context", field.get("context", "{}").replace("'default_price': standard_price, ", ""))
            result["arch"] = etree.tostring(arch, encoding="unicode")
        return result


class ProductTemplate(ProductCostAccess, models.Model):
    """Protect template costs on forms and in the ORM."""

    _inherit = "product.template"
    standard_price = fields.Float(groups=_COST)


class ProductProduct(ProductCostAccess, models.Model):
    """Protect company-dependent costs and computed valuation totals."""

    _inherit = "product.product"
    standard_price = fields.Float(groups=_COST)
    avg_cost = fields.Monetary(groups=_COST)
    total_value = fields.Monetary(groups=_COST)


class StockLot(CostAccess, models.Model):
    """Apply the product policy to lot valuation."""

    _inherit = "stock.lot"
    standard_price = fields.Float(groups=_COST)
    avg_cost = fields.Monetary(groups=_COST)
    total_value = fields.Monetary(groups=_COST)


class SupplierInfo(models.Model):
    """Internal users have native read access to supplier records."""

    _inherit = "product.supplierinfo"
    price = fields.Float(groups=_BUY)
    price_discounted = fields.Float(groups=_BUY)

    def _order_to_sql(self, order, query, *args, **kwargs):
        # Native supplier ordering includes price, even for a read of IDs only.
        if order == self._order and not self._has_field_access(self._fields["price"], "read"):
            order = "sequence, min_qty DESC, id"
        return super()._order_to_sql(order, query, *args, **kwargs)


class PurchaseOrder(models.Model):
    """Keep monetary totals out of the receiving user's view."""

    _inherit = "purchase.order"
    amount_untaxed = fields.Monetary(groups=_BUY)
    amount_tax = fields.Monetary(groups=_BUY)
    amount_total = fields.Monetary(groups=_BUY)
    amount_total_cc = fields.Monetary(groups=_BUY)
    tax_totals = fields.Binary(groups=_BUY)

    def _create_picking(self):
        return _inside(_from_order, super()._create_picking)

    def button_cancel(self):
        """Let Odoo cancel linked receipts when cancelling their PO."""
        return _inside(_from_order, super().button_cancel)


class PurchaseLine(models.Model):
    """Stock users can read purchase lines through purchase_stock."""

    _inherit = "purchase.order.line"
    price_unit = fields.Float(groups=_BUY)
    price_unit_product_uom = fields.Float(groups=_BUY)
    price_unit_discounted = fields.Float(groups=_BUY)
    technical_price_unit = fields.Float(groups=_BUY)
    price_subtotal = fields.Monetary(groups=_BUY)
    price_total = fields.Monetary(groups=_BUY)
    price_tax = fields.Float(groups=_BUY)
    amount_to_invoice_at_date = fields.Float(groups=_BUY)

    def _create_or_update_picking(self):
        # purchase_stock also calls this for new lines on confirmed orders.
        return _inside(_from_order, super()._create_or_update_picking)

    def _update_move_date_deadline(self, new_date):
        return _inside(_from_order, super()._update_move_date_deadline, new_date)

    def write(self, vals):
        """Identify the PO lines whose moves purchase_stock may reprice."""
        if not self.env.user.has_group("sgs.group_sgs_purchase"):
            return super().write(vals)
        # A normal form save can include taxes and technical price fields.
        # Keep nested commands on moves and other related records outside the scope.
        related_fields = (vals.keys() & self._fields.keys()) - {"tax_ids"}
        if any(self._fields[name].type in ("one2many", "many2many") for name in related_fields):
            return super().write(vals)
        self.check_access("write")
        token = _purchase_lines.set(self)
        try:
            return super().write(vals)
        finally:
            _purchase_lines.reset(token)


class SaleOrder(models.Model):
    """Preserve the standard reservation and cancellation workflows."""

    _inherit = "sale.order"

    def _action_confirm(self):
        return _inside(_from_order, super()._action_confirm)

    def _action_cancel(self):
        return _inside(_from_order, super()._action_cancel)


class StockPicking(StockAccess, models.Model):
    """Restrict operational actions even when Odoo grants a salesman write ACL."""

    _inherit = "stock.picking"

    def button_validate(self):
        """Only operational users can complete a receipt or delivery."""
        self.check_access("write")
        return super().button_validate()


class StockMoveLine(StockAccess, models.Model):
    """Stock details inherit the same desk restrictions as their picking."""

    _inherit = "stock.move.line"


class StockMove(StockAccess, CostAccess, models.Model):
    """Protect valuation details, including the explanations containing costs."""

    _inherit = "stock.move"
    # The embedded picking list requests even hidden serial tags. Computing
    # them requires stock.lot read access, including for untracked products.
    lot_ids = fields.Many2many(groups="stock.group_stock_user")
    value = fields.Monetary(groups=_COST)
    remaining_value = fields.Monetary(groups=_COST)
    value_manual = fields.Monetary(groups=_COST)
    value_justification = fields.Text(groups=_COST)
    value_computed_justification = fields.Text(groups=_COST)
    standard_price = fields.Float(groups=_COST)
    price_unit = fields.Float(groups=_BUY)

    def _from_purchase_line_write(self):
        lines = _purchase_lines.get()
        return (
            bool(self and lines)
            and self.env.cr is lines.env.cr
            and self.env.uid == lines.env.uid
            and all(move.purchase_line_id in lines for move in self)
        )

    def write(self, vals):
        """Allow the native price update on open moves of the edited PO line."""
        if (vals.keys() == {"price_unit"} and self._from_purchase_line_write()
                and all(move.state not in ("done", "cancel") for move in self)):
            return _inside(_from_order, super().write, vals)
        return super().write(vals)

    def _set_value(self, correction_quantity=None):
        # purchase_stock revalues receipts already completed when PO demand changes.
        if self._from_purchase_line_write():
            return _inside(_from_order, super()._set_value, correction_quantity)
        return super()._set_value(correction_quantity)

    def _action_confirm(self, merge=True, merge_into=False, create_proc=True):
        # Core merges moves using price_unit as a grouping key.
        return _inside(_valuing, super()._action_confirm, merge, merge_into, create_proc)

    def _action_done(self, cancel_backorder=False):
        # Includes move splits for backorders and stock_account valuation.
        return _inside(_valuing, super()._action_done, cancel_backorder=cancel_backorder)


class StockQuant(models.Model):
    """Enforce the cost group also on the quant aggregation endpoint."""

    _inherit = "stock.quant"
    value = fields.Monetary(groups=_COST)

    def _read_group_select(self, aggregate_spec, query):
        if aggregate_spec.split(":")[0] == "value":
            self._check_field_access(self._fields["value"], "read")
        return super()._read_group_select(aggregate_spec, query)

    def action_apply_inventory(self, *args, **kwargs):
        """Warehouse staff may enter counts but cannot approve adjustments."""
        if not self.env.su and self.env.user.has_groups(_DESK + ",sgs.group_sgs_warehouse"):
            raise AccessError(self.env._("Chỉ quản lý mới được áp dụng kiểm kê."))
        return super().action_apply_inventory(*args, **kwargs)
