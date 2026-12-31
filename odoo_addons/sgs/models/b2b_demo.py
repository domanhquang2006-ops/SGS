from odoo import Command, api, models
from odoo.exceptions import UserError
from odoo.tools.convert import convert_file


class ProductProduct(models.Model):
    """Build the B2B example exclusively from the SGS demo records."""

    _inherit = "product.product"

    @api.model
    def _sgs_setup_b2b_demo(self):
        """Receive two purchases and distribute both SKUs once, in the caller's transaction."""
        central = self.env.ref("sgs.warehouse_wh_central")
        company = central.company_id
        if company.currency_id != self.env.ref("base.VND"):
            return

        self = self.with_company(company)
        # Prices in this fixture are VND. Load the records only after checking
        # the currency, and preserve existing noupdate records on replay.
        convert_file(self.env, "sgs", "demo/b2b_demo.xml", {}, mode="update", noupdate=True)
        products = self.env.ref("sgs.b2b_fifo") | self.env.ref("sgs.b2b_avco")
        orders = self.env.ref("sgs.b2b_po_a") | self.env.ref("sgs.b2b_po_b")
        # An existing order or any stock history means the sample has already been used.
        # In particular, an empty warehouse after a sale must stay empty on upgrade.
        if orders.order_line or any(order.state != "draft" for order in orders):
            return
        if self.env["stock.move"].search_count([("product_id", "in", products.ids)], limit=1):
            return

        for vendor in ("a", "b"):
            order = self.env.ref(f"sgs.b2b_po_{vendor}")
            lines = []
            for sku in ("fifo", "avco"):
                offer = self.env.ref(f"sgs.b2b_price_{sku}_{vendor}")
                lines.append(Command.create({
                    "product_id": offer.product_id.id,
                    "product_qty": 10,
                    "price_unit": offer.price,
                    "tax_ids": [Command.clear()],
                }))
            order.write({"picking_type_id": central.in_type_id.id, "order_line": lines})
            order.button_confirm()
            self._sgs_validate_demo_picking(order.picking_ids)

        for region, quantity in (("hn", 5), ("hcm", 3)):
            regional = self.env.ref(f"sgs.warehouse_wh_{region}")
            route = regional.resupply_route_ids.filtered(lambda r: r.supplier_wh_id == central)
            route.ensure_one()
            for product in products:
                product._sgs_replenish_demo(central, regional, route, quantity)

    def _sgs_replenish_demo(self, central, regional, route, quantity):
        """Use the same two linked moves as the Odoo Replenish action."""
        self.ensure_one()
        self.env["product.replenish"].with_context(default_product_id=self.id).create({
            "warehouse_id": regional.id,
            "route_id": route.id,
            "quantity": quantity,
        }).launch_replenishment()
        moves = self.env["stock.move"].search([
            ("product_id", "=", self.id),
            ("state", "not in", ["done", "cancel"]),
        ])
        transit = central.company_id.internal_transit_location_id
        outbound = moves.filtered(lambda m: m.location_id == central.lot_stock_id and m.location_dest_id == transit)
        inbound = moves.filtered(lambda m: m.location_id == transit and m.location_dest_id == regional.lot_stock_id)
        if len(moves) != 2 or len(inbound) != 1 or len(outbound) != 1 or outbound not in inbound.move_orig_ids:
            raise UserError(self.env._("Tuyến cấp hàng demo phải có hai chặng liên kết qua Transit."))
        self._sgs_validate_demo_picking(outbound.picking_id)
        self._sgs_validate_demo_picking(inbound.picking_id)

    @api.model
    def _sgs_validate_demo_picking(self, picking):
        """Abort the demo transaction if a transfer needs manual intervention."""
        picking.ensure_one()
        picking.action_assign()
        if picking.state == "assigned":
            # A fresh company can otherwise prompt for SMS on its first outbound transfer.
            picking.with_context(skip_sms=True).button_validate()
        if picking.state != "done":
            raise UserError(self.env._("Chưa hoàn tất phiếu demo %s.", picking.display_name))
