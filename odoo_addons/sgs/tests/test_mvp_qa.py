from odoo.exceptions import AccessError, ValidationError
from odoo.tests.common import tagged

from ..services import transfer_service
from .common import SgsMvpCommon


@tagged("post_install", "-at_install", "sgs")
class TestSgsMvpQa(SgsMvpCommon):
    """MVP QA checks for barcode uniqueness (TC-SGS-022) and two-warehouse stock isolation (TC-SGS-023)."""

    def test_tc_sgs_022_unique_active_barcode_and_uom(self):
        """TC-SGS-022: Block duplicate Barcode across active variants (create, write, whitespace, unarchive)."""
        Product = self.env["product.product"]

        for product in (
            self.sku_std_01,
            self.sku_dup_01,
            self.sku_dup_02,
            self.sku_no_stock,
            self.sku_neg_stock,
            self.sku_bc_dup,
        ):
            self.assertEqual(product.type, "consu")
            self.assertTrue(product.is_storable)
            self.assertEqual(product.uom_id, self.uom_unit)

        target_barcode = self.sku_std_01.barcode

        # Duplicate on create must be blocked.
        with self.assertRaises(ValidationError):
            Product.create(
                {
                    "name": "SGS QA Barcode Dup Create",
                    "default_code": "SKU-BC-DUP-CREATE",
                    "barcode": target_barcode,
                    "type": "consu",
                    "is_storable": True,
                    "uom_id": self.uom_unit.id,
                }
            )

        # Whitespace-padded duplicate on create must also be blocked.
        with self.assertRaises(ValidationError):
            Product.create(
                {
                    "name": "SGS QA Barcode Dup Whitespace",
                    "default_code": "SKU-BC-DUP-WS",
                    "barcode": f"  {target_barcode}  ",
                    "type": "consu",
                    "is_storable": True,
                    "uom_id": self.uom_unit.id,
                }
            )

        # Duplicate on write on SKU-BC-DUP must be blocked.
        with self.assertRaises(ValidationError):
            self.sku_bc_dup.write({"barcode": target_barcode})

        # Unarchiving a variant that shares an active barcode must be blocked.
        archived_dup = self._create_storable_product(
            name="SGS QA Archived Barcode Probe",
            default_code="SKU-BC-DUP-ARCH",
            barcode=target_barcode,
            active=False,
        )
        with self.assertRaises(ValidationError):
            archived_dup.write({"active": True})

        # Multiple active products with blank/empty barcodes remain allowed.
        blank_a = self._create_storable_product(
            name="SGS QA Blank Barcode 1",
            default_code="SKU-QA-NOBC-1",
            barcode="   ",
        )
        blank_b = self._create_storable_product(
            name="SGS QA Blank Barcode 2",
            default_code="SKU-QA-NOBC-2",
            barcode=False,
        )
        self.assertFalse(blank_a.barcode)
        self.assertFalse(blank_b.barcode)

    def test_tc_sgs_023_two_mvp_warehouses_and_stock_isolation(self):
        """TC-SGS-023: Verify separate WH-A/WH-B trees, 20/5/15 stock matrix, SKU-DUP/NO/NEG-STOCK & transfer route."""
        self.assertEqual(self.wh_a.company_id, self.wh_b.company_id)
        self.assertNotEqual(self.wh_a.lot_stock_id, self.wh_b.lot_stock_id)
        self.assertFalse(self.wh_a.lot_stock_id.parent_path in self.wh_b.lot_stock_id.parent_path)
        self.assertTrue(self.wh_a.int_type_id)
        self.assertEqual(self.wh_a.int_type_id.code, "internal")

        # staff_a reads WH-A only: 20/5/15 for SKU-STD-01, 0/0/0 for SKU-NO-STOCK, -2/0/-2 for SKU-NEG-STOCK.
        self.assertEqual(
            self.aggregate_stock(self.staff_a.env, self.sku_std_01, self.wh_a),
            (20.0, 5.0, 15.0),
        )
        self.assertEqual(
            self.aggregate_stock(self.staff_a.env, self.sku_no_stock, self.wh_a),
            (0.0, 0.0, 0.0),
        )
        self.assertEqual(
            self.aggregate_stock(self.staff_a.env, self.sku_neg_stock, self.wh_a),
            (-2.0, 0.0, -2.0),
        )

        # Ambiguous keyword SKU-DUP matches both SKU-DUP-01 and SKU-DUP-02 cleanly.
        dup_matches = self.env["product.product"].with_user(self.staff_a).search(
            [("id", "in", [self.sku_dup_01.id, self.sku_dup_02.id]), ("name", "ilike", "Nước Khoáng")]
        )
        self.assertEqual(set(dup_matches.mapped("default_code")), {"SKU-DUP-01", "SKU-DUP-02"})

        # staff_b sees WH-B = 0/0/0 (no leakage from WH-A) and cannot query WH-A.
        self.assertEqual(
            self.aggregate_stock(self.staff_b.env, self.sku_std_01, self.wh_b),
            (0.0, 0.0, 0.0),
        )
        with self.assertRaises(AccessError):
            self.aggregate_stock(self.staff_b.env, self.sku_std_01, self.wh_a)

        # manager_a can inspect both warehouses and create a draft WH-A -> WH-B transfer via prepare_transfer_draft.
        self.assertEqual(
            self.aggregate_stock(self.manager_a.env, self.sku_std_01, self.wh_a),
            (20.0, 5.0, 15.0),
        )
        self.assertEqual(
            self.aggregate_stock(self.manager_a.env, self.sku_std_01, self.wh_b),
            (0.0, 0.0, 0.0),
        )
        prep = transfer_service.prepare_transfer_draft(
            self.manager_a.env,
            {
                "product_id": self.sku_std_01.id,
                "source_warehouse_id": self.wh_a.id,
                "destination_warehouse_id": self.wh_b.id,
                "quantity": 5,
            },
            correlation_id="qa-tc-023",
        )
        self.assertEqual(prep["status"], "ok")
        confirm = self.env["sgs.transfer.proposal"].with_user(self.manager_a).sgs_confirm_proposal(
            prep["data"]["proposal_id"]
        )
        self.assertEqual(confirm["status"], "ok")
        self.assertEqual(confirm["data"]["picking_state"], "draft")
        # Draft picking does not change WH-A stock or reservations.
        self.assertEqual(
            self.aggregate_stock(self.manager_a.env, self.sku_std_01, self.wh_a),
            (20.0, 5.0, 15.0),
        )
