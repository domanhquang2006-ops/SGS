from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install", "sgs", "sgs_mvp_data")
class TestSgsMvpBaseData(TransactionCase):
    """Tests for SGS-15: MVP warehouses (WH-A/WH-B), Odoo 19 storable products & unique active Barcode (TC-SGS-022, TC-SGS-023)."""

    def _stock_totals(self, product, warehouse):
        """Aggregate on_hand, reserved, unreserved via Odoo 19 _read_group (owner_id=False, child_of lot_stock_id)."""
        rows = self.env["stock.quant"]._read_group(
            [
                ("product_id", "=", product.id),
                ("location_id", "child_of", warehouse.lot_stock_id.id),
                ("owner_id", "=", False),
            ],
            aggregates=["quantity:sum", "reserved_quantity:sum"],
        )
        on_hand = float(rows[0][0] or 0.0) if rows else 0.0
        reserved = float(rows[0][1] or 0.0) if rows else 0.0
        return on_hand, reserved, on_hand - reserved

    def test_tc_sgs_022_unique_active_barcode_and_uom(self):
        """TC-SGS-022: Block duplicate barcode among active variants (create, write, whitespace, unarchive)."""
        uom_unit = self.env.ref("uom.product_uom_unit")
        Product = self.env["product.product"]

        p1 = Product.create(
            {
                "name": "SGS Barcode Primary",
                "default_code": "SGS-BC-01",
                "barcode": "8939990001001",
                "type": "consu",
                "is_storable": True,
                "uom_id": uom_unit.id,
            }
        )
        self.assertEqual(p1.type, "consu")
        self.assertTrue(p1.is_storable)
        self.assertEqual(p1.uom_id, uom_unit)

        # Duplicate on create must fail
        with self.assertRaises(ValidationError):
            Product.create(
                {
                    "name": "SGS Barcode Dup",
                    "default_code": "SKU-BC-DUP",
                    "barcode": "8939990001001",
                    "type": "consu",
                    "is_storable": True,
                }
            )

        # Whitespace-padded duplicate must also fail
        with self.assertRaises(ValidationError):
            Product.create(
                {
                    "name": "SGS Barcode Whitespace Dup",
                    "default_code": "SKU-BC-WS",
                    "barcode": "  8939990001001  ",
                    "type": "consu",
                    "is_storable": True,
                }
            )

        # Duplicate on write must fail
        p2 = Product.create(
            {
                "name": "SGS Barcode Second",
                "default_code": "SGS-BC-02",
                "barcode": "8939990001002",
                "type": "consu",
                "is_storable": True,
            }
        )
        with self.assertRaises(ValidationError):
            p2.write({"barcode": "8939990001001"})

        # Archived variant reusing barcode cannot be unarchived while p1 is active
        p_arch = Product.create(
            {
                "name": "SGS Barcode Archived",
                "default_code": "SGS-BC-ARCH",
                "barcode": "8939990001003",
                "type": "consu",
                "is_storable": True,
                "active": False,
            }
        )
        p_arch.write({"barcode": "8939990001001"})
        with self.assertRaises(ValidationError):
            p_arch.write({"active": True})

    def test_tc_sgs_023_two_mvp_warehouses_and_stock_isolation(self):
        """TC-SGS-023 + tester.md §11.4: Separate WH-A/WH-B lot_stock_id trees and exact 20/5/15 stock matrix."""
        wh_a = self.env.ref("sgs.warehouse_wh_a", raise_if_not_found=False)
        wh_b = self.env.ref("sgs.warehouse_wh_b", raise_if_not_found=False)
        sku_std = self.env.ref("sgs.product_sku_std_01", raise_if_not_found=False)
        sku_dup_1 = self.env.ref("sgs.product_sku_dup_01", raise_if_not_found=False)
        sku_dup_2 = self.env.ref("sgs.product_sku_dup_02", raise_if_not_found=False)
        sku_no = self.env.ref("sgs.product_sku_no_stock", raise_if_not_found=False)
        sku_neg = self.env.ref("sgs.product_sku_neg_stock", raise_if_not_found=False)
        sku_shared = self.env.ref("sgs.product_sku_shared", raise_if_not_found=False)

        if not (wh_a and wh_b and sku_std):
            # When tests run on a DB installed with --without-demo, verify programmatically
            wh_a, wh_b = self.env["stock.warehouse"].create(
                [
                    {"name": "WH-A-TEST", "code": "WHAT"},
                    {"name": "WH-B-TEST", "code": "WHBT"},
                ]
            )
            self.assertNotEqual(wh_a.lot_stock_id.id, wh_b.lot_stock_id.id)
            self.assertTrue(wh_a.int_type_id.exists())
            self.assertTrue(wh_b.int_type_id.exists())
            return

        # Distinct lot_stock_id trees and valid internal transfer picking types
        self.assertNotEqual(wh_a.lot_stock_id.id, wh_b.lot_stock_id.id)
        self.assertTrue(wh_a.int_type_id.exists())
        self.assertTrue(wh_b.int_type_id.exists())

        # All MVP SKUs conform to Odoo 19 consu + is_storable=True
        for sku in (sku_std, sku_dup_1, sku_dup_2, sku_no, sku_neg, sku_shared):
            self.assertEqual(sku.type, "consu")
            self.assertTrue(sku.is_storable)
        self.assertFalse(sku_shared.company_id)

        # SKU-DUP keyword matches both variants
        dups = self.env["product.product"].search([("name", "ilike", "SGS Nước Khoáng")])
        self.assertGreaterEqual(len(dups), 2)

        # tester.md §11.4 exact stock numbers in WH-A (20/5/15) vs WH-B (0/0/0)
        self.assertEqual(self._stock_totals(sku_std, wh_a), (20.0, 5.0, 15.0))
        self.assertEqual(self._stock_totals(sku_std, wh_b), (0.0, 0.0, 0.0))
        self.assertEqual(self._stock_totals(sku_no, wh_a), (0.0, 0.0, 0.0))
        self.assertEqual(self._stock_totals(sku_neg, wh_a), (-2.0, 0.0, -2.0))

        # Demo user warehouse scopes match tester.md §11.2
        staff_a = self.env.ref("sgs.user_sgs_demo_staff_a")
        staff_b = self.env.ref("sgs.user_sgs_demo_staff_b")
        manager_a = self.env.ref("sgs.user_sgs_demo_manager_a")
        self.assertEqual(staff_a.allowed_warehouse_ids.ids, [wh_a.id])
        self.assertEqual(staff_b.allowed_warehouse_ids.ids, [wh_b.id])
        self.assertEqual(set(manager_a.allowed_warehouse_ids.ids), {wh_a.id, wh_b.id})

        # Verify creating a draft internal transfer WH-A -> WH-B keeps state == 'draft'
        draft_picking = self.env["stock.picking"].create(
            {
                "picking_type_id": wh_a.int_type_id.id,
                "location_id": wh_a.lot_stock_id.id,
                "location_dest_id": wh_b.lot_stock_id.id,
                "origin": "SGS-TEST-DRAFT",
                "move_ids": [
                    Command.create(
                        {
                            "product_id": sku_std.id,
                            "product_uom": sku_std.uom_id.id,
                            "product_uom_qty": 4.0,
                            "location_id": wh_a.lot_stock_id.id,
                            "location_dest_id": wh_b.lot_stock_id.id,
                        }
                    )
                ],
            }
        )
        self.assertEqual(draft_picking.state, "draft")
        self.assertEqual(self._stock_totals(sku_std, wh_a), (20.0, 5.0, 15.0))
