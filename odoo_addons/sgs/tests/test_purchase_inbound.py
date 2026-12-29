from datetime import date, timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install", "sgs", "sgs_purchase")
class TestSgsPurchaseInbound(TransactionCase):
    """Tests for SGS-24 (FR-PUR-001, FR-PUR-002 / TC-PUR-01..03): inbound POs to WH-CENTRAL & Backorders."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.main_company = cls.env.ref("base.main_company")
        cls.wh_central = cls.env.ref("sgs.warehouse_wh_central")
        cls.vendor = cls.env["res.partner"].create({
            "name": "SGS Test Manufacturer Co.",
            "supplier_rank": 1,
        })
        cls.product = cls.env["product.product"].create({
            "name": "SGS Inbound Probe Product",
            "default_code": "SKU-PUR-TEST-01",
            "type": "consu",
            "is_storable": True,
            "uom_id": cls.env.ref("uom.product_uom_unit").id,
            "standard_price": 80000.0,
        })
        cls.supplierinfo = cls.env["product.supplierinfo"].create({
            "partner_id": cls.vendor.id,
            "product_tmpl_id": cls.product.product_tmpl_id.id,
            "product_id": cls.product.id,
            "company_id": cls.main_company.id,
            "currency_id": cls.main_company.currency_id.id,
            "min_qty": 5.0,
            "price": 100000.0,
            "delay": 4,
        })
        cls.purchase_user = cls._make_user(
            "sgs_test_purchase_24",
            [
                "base.group_user",
                "sgs.group_sgs_chat_user",
                "purchase.group_purchase_user",
            ],
            [cls.wh_central],
        )
        cls.warehouse_user = cls._make_user(
            "sgs_test_wh_24",
            [
                "base.group_user",
                "sgs.group_sgs_chat_user",
                "stock.group_stock_user",
            ],
            [cls.wh_central],
        )

    @classmethod
    def _make_user(cls, login, group_xmlids, warehouses, company=None):
        target_company = company or cls.main_company
        return cls.env["res.users"].create({
            "name": login,
            "login": login,
            "email": f"{login}@example.com",
            "company_id": target_company.id,
            "company_ids": [Command.set([target_company.id])],
            "group_ids": [Command.set([cls.env.ref(x).id for x in group_xmlids])],
            "allowed_warehouse_ids": [Command.set([w.id for w in warehouses])],
        })

    def _on_hand_wh_central(self, product):
        rows = self.env["stock.quant"]._read_group(
            [
                ("product_id", "=", product.id),
                ("location_id", "child_of", self.wh_central.lot_stock_id.id),
                ("owner_id", "=", False),
            ],
            aggregates=["quantity:sum"],
        )
        return float(rows[0][0] or 0.0) if rows else 0.0

    def _create_confirmed_po(self, qty=10.0, user=None):
        env = self.env(user=user) if user else self.env
        po = env["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [
                Command.create({
                    "product_id": self.product.id,
                    "product_qty": qty,
                    "product_uom_id": self.product.uom_id.id,
                })
            ],
        })
        po.button_confirm()
        return po

    def test_default_picking_type_targets_wh_central_and_falls_back_other_company(self):
        """FR-PUR-001: New RFQ/PO in main company defaults to WH-CENTRAL: Receipts; other company falls back safely."""
        po_env = self.env(user=self.purchase_user)["purchase.order"]
        draft_po = po_env.new({"partner_id": self.vendor.id})
        self.assertEqual(draft_po.picking_type_id, self.wh_central.in_type_id)

        other_company = self.env["res.company"].create({"name": "SGS Purchase Branch Co"})
        other_user = self._make_user(
            "sgs_test_purchase_other_co",
            ["base.group_user", "purchase.group_purchase_user"],
            [],
            company=other_company,
        )
        other_po = self.env(user=other_user)["purchase.order"].with_company(other_company).new(
            {"partner_id": self.vendor.id}
        )
        self.assertTrue(other_po.picking_type_id.exists())
        self.assertEqual(other_po.picking_type_id.code, "incoming")
        self.assertEqual(other_po.picking_type_id.warehouse_id.company_id, other_company)
        self.assertNotEqual(other_po.picking_type_id, self.wh_central.in_type_id)

    def test_supplierinfo_pricelist_lead_time_and_constraints(self):
        """FR-PUR-001: Vendor pricelist & Lead Time populate PO line; negative price/min_qty/delay/bad dates fail."""
        order_dt = fields.Datetime.to_datetime("2026-12-30 09:00:00")
        po = self.env(user=self.purchase_user)["purchase.order"].create({
            "partner_id": self.vendor.id,
            "date_order": order_dt,
            "order_line": [
                Command.create({
                    "product_id": self.product.id,
                    "product_qty": 10.0,
                    "product_uom_id": self.product.uom_id.id,
                })
            ],
        })
        line = po.order_line[0]
        self.assertEqual(line.price_unit, 100000.0)
        expected_date = (order_dt + timedelta(days=4)).date()
        self.assertEqual(line.date_planned.date(), expected_date)

        with self.assertRaises(ValidationError):
            self.env["product.supplierinfo"].create({
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "price": -1.0,
            })
        with self.assertRaises(ValidationError):
            self.env["product.supplierinfo"].create({
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "min_qty": -5.0,
            })
        with self.assertRaises(ValidationError):
            self.env["product.supplierinfo"].create({
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "delay": -2,
            })
        with self.assertRaises(ValidationError):
            self.env["product.supplierinfo"].create({
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.product.product_tmpl_id.id,
                "date_start": date(2026, 12, 31),
                "date_end": date(2026, 12, 1),
            })

    def test_confirm_po_blocks_empty_and_non_positive_qty_lines(self):
        """FR-PUR-001: Block confirming empty POs or POs with zero/negative product quantities."""
        empty_po = self.env(user=self.purchase_user)["purchase.order"].create({
            "partner_id": self.vendor.id,
        })
        with self.assertRaises(UserError):
            empty_po.button_confirm()

        note_only_po = self.env(user=self.purchase_user)["purchase.order"].create({
            "partner_id": self.vendor.id,
            "order_line": [
                Command.create({"display_type": "line_note", "name": "Ghi chú", "product_qty": 0.0})
            ],
        })
        with self.assertRaises(UserError):
            note_only_po.button_confirm()

        for bad_qty in (0.0, -3.0):
            with self.subTest(qty=bad_qty):
                po = self.env(user=self.purchase_user)["purchase.order"].create({
                    "partner_id": self.vendor.id,
                    "order_line": [
                        Command.create({
                            "product_id": self.product.id,
                            "product_qty": bad_qty,
                            "product_uom_id": self.product.uom_id.id,
                        })
                    ],
                })
                with self.assertRaises(UserError):
                    po.button_confirm()

    def test_tc_pur_01_confirm_po_creates_wh_central_receipt_and_full_receive(self):
        """TC-PUR-01: Confirm PO generates incoming receipt to WH-CENTRAL with origin=PO; full receive updates On Hand."""
        before_qty = self._on_hand_wh_central(self.product)
        po = self._create_confirmed_po(qty=10.0, user=self.purchase_user)
        self.assertEqual(po.state, "purchase")
        self.assertEqual(len(po.picking_ids), 1)

        picking = po.picking_ids[0]
        self.assertEqual(picking.picking_type_id, self.wh_central.in_type_id)
        self.assertEqual(picking.picking_type_code, "incoming")
        self.assertEqual(picking.location_dest_id, self.wh_central.lot_stock_id)
        self.assertEqual(picking.origin, po.name)
        self.assertFalse(picking.sgs_wait_full)
        self.assertEqual(picking.move_ids.purchase_line_id, po.order_line)

        wh_picking = self.env(user=self.warehouse_user)["stock.picking"].browse(picking.id)
        wh_picking.move_ids.write({"quantity": 10.0, "picked": True})
        res = wh_picking.button_validate()
        self.assertTrue(res is True)
        self.assertEqual(wh_picking.state, "done")
        self.assertEqual(self._on_hand_wh_central(self.product), before_qty + 10.0)
        self.assertEqual(len(po.picking_ids), 1)
        self.assertEqual(po.order_line[0].qty_received, 10.0)

    def test_tc_pur_02_partial_receipt_create_backorder_and_complete(self):
        """TC-PUR-02: Partial receipt with Create Backorder splits remaining qty and finishes cleanly on 2nd receipt."""
        before_qty = self._on_hand_wh_central(self.product)
        po = self._create_confirmed_po(qty=10.0, user=self.purchase_user)
        picking = self.env(user=self.warehouse_user)["stock.picking"].browse(po.picking_ids.id)

        picking.move_ids.write({"quantity": 6.0, "picked": True})
        action = picking.button_validate()
        self.assertIsInstance(action, dict)
        self.assertEqual(action.get("res_model"), "stock.backorder.confirmation")

        wizard = (
            self.env(user=self.warehouse_user)[action["res_model"]]
            .with_context(**action["context"])
            .create({})
        )
        wizard.process()

        self.assertEqual(picking.state, "done")
        self.assertEqual(self._on_hand_wh_central(self.product), before_qty + 6.0)

        po.invalidate_recordset(["picking_ids"])
        self.assertEqual(len(po.picking_ids), 2)
        backorder = (po.picking_ids - picking)[0]
        self.assertEqual(backorder.backorder_id, picking)
        self.assertEqual(backorder.origin, po.name)
        self.assertEqual(backorder.location_dest_id, self.wh_central.lot_stock_id)
        self.assertEqual(backorder.state, "assigned")
        self.assertEqual(sum(backorder.move_ids.mapped("product_uom_qty")), 4.0)

        wh_backorder = self.env(user=self.warehouse_user)["stock.picking"].browse(backorder.id)
        wh_backorder.move_ids.write({"quantity": 4.0, "picked": True})
        res = wh_backorder.button_validate()
        self.assertTrue(res is True)
        self.assertEqual(wh_backorder.state, "done")
        self.assertEqual(self._on_hand_wh_central(self.product), before_qty + 10.0)
        self.assertEqual(po.order_line[0].qty_received, 10.0)

    def test_tc_pur_03_partial_receipt_no_backorder_closes_remainder(self):
        """TC-PUR-03: Partial receipt with No Backorder closes remaining qty without creating a backorder picking."""
        before_qty = self._on_hand_wh_central(self.product)
        po = self._create_confirmed_po(qty=10.0, user=self.purchase_user)
        picking = self.env(user=self.warehouse_user)["stock.picking"].browse(po.picking_ids.id)

        picking.move_ids.write({"quantity": 7.0, "picked": True})
        action = picking.button_validate()
        self.assertIsInstance(action, dict)
        self.assertEqual(action.get("res_model"), "stock.backorder.confirmation")

        wizard = (
            self.env(user=self.warehouse_user)[action["res_model"]]
            .with_context(**action["context"])
            .create({})
        )
        wizard.process_cancel_backorder()

        self.assertEqual(picking.state, "done")
        self.assertEqual(self._on_hand_wh_central(self.product), before_qty + 7.0)
        po.invalidate_recordset(["picking_ids"])
        self.assertEqual(len(po.picking_ids), 1)
        self.assertFalse(self.env["stock.picking"].search([("backorder_id", "=", picking.id)]))
        self.assertEqual(po.order_line[0].qty_received, 7.0)

    def test_purchase_permissions_and_sidebar_menu_visibility(self):
        """Verify Purchase vs Warehouse ACL separation and role-scoped SGS sidebar menus."""
        with self.assertRaises(AccessError):
            self.env(user=self.warehouse_user)["purchase.order"].create({
                "partner_id": self.vendor.id,
            })

        po = self._create_confirmed_po(qty=5.0, user=self.purchase_user)
        picking = self.env(user=self.purchase_user)["stock.picking"].browse(po.picking_ids.id)
        with self.assertRaises(AccessError):
            picking.button_validate()
        self.assertEqual(po.picking_ids[0].state, "assigned")

        menu_purchase = self.env.ref("sgs.menu_purchase_orders")
        menu_incoming = self.env.ref("sgs.menu_incoming_pickings")
        visible_purchase = self.env(user=self.purchase_user)["ir.ui.menu"]._visible_menu_ids()
        visible_warehouse = self.env(user=self.warehouse_user)["ir.ui.menu"]._visible_menu_ids()

        self.assertIn(menu_purchase.id, visible_purchase)
        self.assertNotIn(menu_incoming.id, visible_purchase)
        self.assertNotIn(menu_purchase.id, visible_warehouse)
        self.assertIn(menu_incoming.id, visible_warehouse)
