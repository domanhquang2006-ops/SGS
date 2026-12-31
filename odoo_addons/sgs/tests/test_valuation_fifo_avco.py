import inspect

from odoo import Command
from odoo.tests.common import TransactionCase, tagged

from ..services import valuation_service
from ..services.valuation_service import get_product_valuation_summary, reconcile_valuation


@tagged("post_install", "-at_install", "sgs", "sgs_valuation")
class TestSgsValuationFifoAvco(TransactionCase):
    """Tests for SGS-29 (FR-VAL-001 / BR-02 / TC-VAL-01..02): parallel FIFO & AVCO on Odoo 19."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref("base.main_company")
        cls.wh_central = cls.env.ref("sgs.warehouse_wh_central")
        cls.cat_fifo = cls.env.ref("sgs.product_category_sgs_fifo")
        cls.cat_avco = cls.env.ref("sgs.product_category_sgs_avco")
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")

        cls.vendor = cls.env["res.partner"].create({
            "name": "SGS-29 Test Vendor",
            "supplier_rank": 1,
        })
        cls.customer = cls.env["res.partner"].create({
            "name": "SGS-29 Test Supermarket",
            "customer_rank": 1,
        })

    def _make_product(self, code, name, category):
        return self.env["product.product"].create({
            "name": name,
            "default_code": code,
            "type": "consu",
            "is_storable": True,
            "uom_id": self.uom_unit.id,
            "categ_id": category.id,
            "company_id": self.company.id,
        })

    def _receive_via_po(self, product, qty, unit_price):
        po = self.env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "company_id": self.company.id,
            "order_line": [Command.create({
                "product_id": product.id,
                "product_qty": qty,
                "product_uom_id": self.uom_unit.id,
                "price_unit": unit_price,
            })],
        })
        po.button_confirm()
        picking = po.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))[:1]
        self.assertTrue(picking, "Confirmed PO must generate an incoming receipt")
        for move in picking.move_ids:
            move.quantity = qty
            if "picked" in move._fields:
                move.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return po, picking

    def _deliver_via_so(self, product, qty, sale_price=150000.0):
        so = self.env["sale.order"].create({
            "partner_id": self.customer.id,
            "company_id": self.company.id,
            "warehouse_id": self.wh_central.id,
            "order_line": [Command.create({
                "product_id": product.id,
                "product_uom_qty": qty,
                "price_unit": sale_price,
            })],
        })
        so.action_confirm()
        picking = so.picking_ids.filtered(lambda p: p.state not in ("done", "cancel"))[:1]
        self.assertTrue(picking, "Confirmed SO must generate an outgoing delivery")
        picking.action_assign()
        for move in picking.move_ids:
            move.quantity = qty
            if "picked" in move._fields:
                move.picked = True
        picking.button_validate()
        self.assertEqual(picking.state, "done")
        return so, picking

    def test_sgs_valuation_categories_seeded_parallel(self):
        self.assertEqual(self.cat_fifo.property_cost_method, "fifo")
        self.assertEqual(self.cat_fifo.property_valuation, "periodic")
        self.assertEqual(self.cat_avco.property_cost_method, "average")
        self.assertEqual(self.cat_avco.property_valuation, "periodic")
        self.assertNotEqual(self.cat_fifo.id, self.cat_avco.id)

    def test_tc_val_01_fifo_two_lots_po_to_so_cogs_and_remaining(self):
        prod = self._make_product("SKU-VAL29-FIFO", "SGS-29 FIFO Item", self.cat_fifo)
        self._receive_via_po(prod, 10.0, 100000.0)
        self._receive_via_po(prod, 10.0, 120000.0)
        prod.invalidate_recordset()

        before = get_product_valuation_summary(self.env, prod.id, correlation_id="val29-fifo-pre")
        self.assertEqual(before["status"], "ok", before)
        self.assertAlmostEqual(before["data"]["total_in_value"], 2200000.0, places=2)
        self.assertAlmostEqual(before["data"]["total_value"], 2200000.0, places=2)
        self.assertAlmostEqual(before["data"]["qty_available"], 20.0, places=2)

        self._deliver_via_so(prod, 12.0)
        prod.invalidate_recordset()

        res = reconcile_valuation(self.env, prod.id, correlation_id="val29-fifo-post")
        self.assertEqual(res["status"], "ok", res)
        self.assertEqual(res["correlation_id"], "val29-fifo-post")
        data = res["data"]
        self.assertEqual(data["cost_method"], "fifo")
        self.assertEqual(data["valuation"], "periodic")
        self.assertAlmostEqual(data["total_in_qty"], 20.0, places=2)
        self.assertAlmostEqual(data["total_in_value"], 2200000.0, places=2)
        self.assertAlmostEqual(data["total_out_qty"], 12.0, places=2)
        # FIFO hand calculation: 10 * 100,000 + 2 * 120,000 = 1,240,000
        self.assertAlmostEqual(data["total_cogs_value"], 1240000.0, places=2)
        # Remaining 8 units from Lot 2 @ 120,000 = 960,000
        self.assertAlmostEqual(data["remaining_qty"], 8.0, places=2)
        self.assertAlmostEqual(data["remaining_value"], 960000.0, places=2)
        self.assertAlmostEqual(data["total_value"], 960000.0, places=2)
        self.assertAlmostEqual(data["standard_price"], 120000.0, places=2)
        self.assertAlmostEqual(data["avg_cost"], 120000.0, places=2)
        self.assertEqual(len(data["inbound_layers"]), 2)
        self.assertAlmostEqual(data["inbound_layers"][0]["remaining_qty"], 0.0, places=2)
        self.assertAlmostEqual(data["inbound_layers"][1]["remaining_qty"], 8.0, places=2)
        self.assertAlmostEqual(data["inbound_layers"][1]["remaining_value"], 960000.0, places=2)
        self.assertTrue(data["balanced"])
        self.assertTrue(data["observed_at"].endswith("Z"))

    def test_tc_val_02_avco_two_lots_po_to_so_cogs_and_remaining(self):
        prod = self._make_product("SKU-VAL29-AVCO", "SGS-29 AVCO Item", self.cat_avco)
        self._receive_via_po(prod, 10.0, 100000.0)
        self._receive_via_po(prod, 10.0, 120000.0)
        prod.invalidate_recordset()

        before = get_product_valuation_summary(self.env, prod.id, correlation_id="val29-avco-pre")
        self.assertEqual(before["status"], "ok", before)
        self.assertAlmostEqual(before["data"]["standard_price"], 110000.0, places=2)
        self.assertAlmostEqual(before["data"]["avg_cost"], 110000.0, places=2)
        self.assertAlmostEqual(before["data"]["total_value"], 2200000.0, places=2)

        self._deliver_via_so(prod, 12.0)
        prod.invalidate_recordset()

        res = reconcile_valuation(self.env, prod.id, correlation_id="val29-avco-post")
        self.assertEqual(res["status"], "ok", res)
        data = res["data"]
        self.assertEqual(data["cost_method"], "average")
        self.assertEqual(data["valuation"], "periodic")
        self.assertAlmostEqual(data["total_in_qty"], 20.0, places=2)
        self.assertAlmostEqual(data["total_in_value"], 2200000.0, places=2)
        self.assertAlmostEqual(data["total_out_qty"], 12.0, places=2)
        # AVCO hand calculation: 12 * 110,000 = 1,320,000; remaining 8 * 110,000 = 880,000
        self.assertAlmostEqual(data["total_cogs_value"], 1320000.0, places=2)
        self.assertAlmostEqual(data["remaining_qty"], 8.0, places=2)
        self.assertAlmostEqual(data["remaining_value"], 880000.0, places=2)
        self.assertAlmostEqual(data["total_value"], 880000.0, places=2)
        self.assertAlmostEqual(data["standard_price"], 110000.0, places=2)
        self.assertAlmostEqual(data["avg_cost"], 110000.0, places=2)
        self.assertTrue(data["balanced"])

    def test_parallel_fifo_and_avco_in_same_database_independent(self):
        fifo_prod = self._make_product("SKU-VAL29-PAR-F", "SGS-29 Parallel FIFO", self.cat_fifo)
        avco_prod = self._make_product("SKU-VAL29-PAR-A", "SGS-29 Parallel AVCO", self.cat_avco)

        for prod in (fifo_prod, avco_prod):
            self._receive_via_po(prod, 10.0, 100000.0)
            self._receive_via_po(prod, 10.0, 120000.0)
            self._deliver_via_so(prod, 12.0)
            prod.invalidate_recordset()

        fifo_res = reconcile_valuation(self.env, fifo_prod.id)["data"]
        avco_res = reconcile_valuation(self.env, avco_prod.id)["data"]

        self.assertAlmostEqual(fifo_res["total_cogs_value"], 1240000.0, places=2)
        self.assertAlmostEqual(avco_res["total_cogs_value"], 1320000.0, places=2)
        self.assertAlmostEqual(fifo_res["remaining_value"], 960000.0, places=2)
        self.assertAlmostEqual(avco_res["remaining_value"], 880000.0, places=2)
        self.assertTrue(fifo_res["balanced"])
        self.assertTrue(avco_res["balanced"])

    def test_valuation_service_invalid_input_not_found_and_zero_sudo(self):
        for bad_id in (0, -5, True, "123", None):
            res = get_product_valuation_summary(self.env, bad_id, correlation_id="val29-bad")
            self.assertEqual(res["status"], "error")
            self.assertEqual(res["error_code"], "INVALID_INPUT")
            self.assertIsNone(res["data"])

        missing = get_product_valuation_summary(self.env, 999999999, correlation_id="val29-404")
        self.assertEqual(missing["status"], "error")
        self.assertEqual(missing["error_code"], "NOT_FOUND")
        self.assertIsNone(missing["data"])

        self.assertNotIn(".sudo(", inspect.getsource(valuation_service))
