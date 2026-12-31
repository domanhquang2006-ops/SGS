from odoo import Command
from odoo.tests.common import TransactionCase, tagged

from ..services.valuation_service import reconcile_valuation


@tagged("post_install", "-at_install", "sgs", "sgs_b2b_demo")
class TestB2BDemo(TransactionCase):
    """Check demo data, stock routes and compatibility with SGS-29 valuation."""

    def setUp(self):
        super().setUp()
        central = self.env.ref("sgs.warehouse_wh_central")
        if central.company_id.currency_id != self.env.ref("base.VND"):
            self.skipTest("B2B purchases and opening stock are available only in VND demo databases")

    def test_b2b_catalog_and_receipts(self):
        """The same two SKUs must be received once from each supplier at its quoted price."""
        for channel in ("supermarket", "online"):
            self.assertGreater(self.env.ref(f"sgs.b2b_{channel}").customer_rank, 0)
        central = self.env.ref("sgs.warehouse_wh_central")
        for sku, method in (("fifo", "fifo"), ("avco", "average")):
            product = self.env.ref(f"sgs.b2b_{sku}")
            category = self.env.ref(f"sgs.product_category_sgs_{sku}")
            legacy = self.env.ref(f"sgs.b2b_category_{sku}", raise_if_not_found=False)
            self.assertIn(product.categ_id, category | legacy if legacy else category)
            self.assertEqual((product.cost_method, product.valuation), (method, "periodic"))
        for vendor, price, days in (("a", 100000, 3), ("b", 120000, 2)):
            order = self.env.ref(f"sgs.b2b_po_{vendor}")
            self.assertEqual(order.partner_id, self.env.ref(f"sgs.b2b_vendor_{vendor}"))
            self.assertGreater(order.partner_id.supplier_rank, 0)
            self.assertEqual(order.currency_id, central.company_id.currency_id)
            self.assertEqual(order.picking_type_id, central.in_type_id)
            self.assertEqual(len(order.picking_ids), 1)
            self.assertEqual(order.picking_ids.state, "done")
            self.assertEqual(len(order.order_line), 2)
            for sku in ("fifo", "avco"):
                product = self.env.ref(f"sgs.b2b_{sku}")
                self.assertEqual(product.default_code, f"SKU-{sku.upper()}-01")
                self.assertTrue(product.is_storable and product.barcode)
                offer = self.env.ref(f"sgs.b2b_price_{sku}_{vendor}")
                self.assertEqual((offer.partner_id, offer.product_id), (order.partner_id, product))
                self.assertEqual((offer.price, offer.delay), (price, days))
                line = order.order_line.filtered(lambda line: line.product_id == product)
                self.assertEqual((line.product_qty, line.qty_received, line.price_unit), (10, 10, price))

    def test_b2b_stock_and_replay(self):
        """Replaying setup must preserve stock and the original purchase and transfer history."""
        products = self.env.ref("sgs.b2b_fifo") | self.env.ref("sgs.b2b_avco")
        self.assertEqual(len(set(products.mapped("barcode"))), 2)
        locations = [self.env.ref(f"sgs.warehouse_wh_{name}").lot_stock_id for name in ("central", "hn", "hcm")]
        locations.append(self.env.ref("base.main_company").internal_transit_location_id)
        domain = [("product_id", "in", products.ids)]
        moves = self.env["stock.move"].search(domain)
        self.assertEqual(len(moves), 12)
        self.assertTrue(all(move.state == "done" for move in moves))
        products._sgs_setup_b2b_demo()
        self.assertEqual(self.env["stock.move"].search(domain), moves)
        for product in products:
            for location, expected in zip(locations, (12, 5, 3, 0)):
                quants = self.env["stock.quant"].search([
                    ("product_id", "=", product.id), ("location_id", "child_of", location.id),
                ])
                self.assertEqual(sum(quants.mapped("quantity")), expected)
                self.assertEqual(sum(quants.mapped("reserved_quantity")), 0)

    def test_replay_preserves_empty_central_stock(self):
        """A later transfer must not cause demo stock to be topped up on replay."""
        product = self.env.ref("sgs.b2b_fifo")
        central = self.env.ref("sgs.warehouse_wh_central")
        hn = self.env.ref("sgs.warehouse_wh_hn")
        route = hn.resupply_route_ids.filtered(lambda r: r.supplier_wh_id == central)
        product._sgs_replenish_demo(central, hn, route, 12)
        moves = self.env["stock.move"].search([("product_id", "=", product.id)])
        product._sgs_setup_b2b_demo()
        self.assertEqual(self.env["stock.move"].search([("product_id", "=", product.id)]), moves)
        for warehouse, expected in ((central, 0), (hn, 17)):
            quants = self.env["stock.quant"].search([
                ("product_id", "=", product.id),
                ("location_id", "child_of", warehouse.lot_stock_id.id),
            ])
            self.assertEqual(sum(quants.mapped("quantity")), expected)

    def test_demo_fifo_and_avco_after_sale(self):
        """Shipping 12 from Central values only the sale, not regional resupply."""
        central = self.env.ref("sgs.warehouse_wh_central")
        for sku, cogs, remaining in (("fifo", 1240000, 960000), ("avco", 1320000, 880000)):
            with self.subTest(sku=sku):
                product = self.env.ref(f"sgs.b2b_{sku}")
                order = self.env["sale.order"].create({
                    "partner_id": self.env.ref("sgs.b2b_supermarket").id,
                    "warehouse_id": central.id,
                    "order_line": [Command.create({
                        "product_id": product.id,
                        "product_uom_qty": 12,
                    })],
                })
                order.action_confirm()
                product._sgs_validate_demo_picking(order.picking_ids)
                result = reconcile_valuation(self.env, product.id)
                self.assertEqual(result["status"], "ok", result)
                data = result["data"]
                self.assertTrue(data["balanced"])
                self.assertEqual((data["total_in_qty"], data["total_out_qty"], data["remaining_qty"]), (20, 12, 8))
                self.assertEqual((data["total_cogs_value"], data["remaining_value"]), (cogs, remaining))


@tagged("post_install", "-at_install", "sgs", "sgs_b2b_demo")
class TestB2BDemoCurrency(TransactionCase):
    """A generic Odoo demo database must stay free of priced VND fixtures."""

    def test_non_vnd_demo_skips_catalog_and_purchases(self):
        company = self.env.ref("sgs.warehouse_wh_central").company_id
        if company.currency_id == self.env.ref("base.VND"):
            self.skipTest("Requires an Odoo demo company in a currency other than VND")
        self.env["product.product"]._sgs_setup_b2b_demo()
        self.assertFalse(self.env["ir.model.data"].search_count([
            ("module", "=", "sgs"), ("name", "=like", "b2b_%"),
        ]))
        self.assertFalse(self.env["purchase.order"].search_count([
            ("partner_ref", "in", ("SGS-B2B-A", "SGS-B2B-B")),
        ]))
