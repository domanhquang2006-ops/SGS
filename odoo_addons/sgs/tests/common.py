from odoo import Command
from odoo.tests.common import TransactionCase, new_test_user


class SgsMvpCommon(TransactionCase):
    """Shared MVP QA fixtures and helpers for SGS TransactionCase suites (SGS-17 / SGS-22).

    Establishes the canonical WH-A / WH-B warehouses, QA user personas
    (sgs_qa_staff_a, sgs_qa_manager_a, sgs_qa_staff_b, ...), and the MVP SKU
    matrix (SKU-STD-01 = 20/5/15, SKU-DUP-01/02, SKU-NO-STOCK, SKU-NEG-STOCK,
    SKU-BC-DUP) in real PostgreSQL without sudo() stock shortcuts.
    """

    @classmethod
    def _create_qa_actor(cls, login, groups, warehouses, companies=None):
        """Create an internal user bound to allowed warehouses and companies."""
        allowed_companies = companies or cls.company
        user = new_test_user(
            cls.env,
            login=login,
            groups=groups,
            company_id=cls.company.id,
            company_ids=[Command.set(allowed_companies.ids)],
        )
        user.write({"allowed_warehouse_ids": [Command.set(warehouses.ids)]})
        return user.with_user(user).with_context(allowed_company_ids=[cls.company.id])

    @classmethod
    def _create_storable_product(cls, *, name, default_code, barcode=False, active=True):
        """Create an Odoo 19 storable product (type='consu', is_storable=True)."""
        return cls.env["product.product"].create(
            {
                "name": name,
                "default_code": default_code,
                "barcode": barcode,
                "type": "consu",
                "is_storable": True,
                "tracking": "none",
                "active": active,
                "uom_id": cls.uom_unit.id,
            }
        )

    @classmethod
    def _apply_inventory(cls, product, location, qty, owner=False):
        """Seed inventory quantity via standard Odoo inventory adjustment."""
        vals = {
            "product_id": product.id,
            "location_id": location.id,
            "inventory_quantity": qty,
        }
        if owner:
            vals["owner_id"] = owner.id
        cls.env["stock.quant"].with_context(inventory_mode=True).create(vals).action_apply_inventory()

    @classmethod
    def _reserve_internal(cls, product, source_location, dest_warehouse, qty, origin):
        """Reserve stock using standard confirmed/assigned internal transfer."""
        picking = cls.env["stock.picking"].create(
            {
                "picking_type_id": cls.wh_a.int_type_id.id,
                "location_id": source_location.id,
                "location_dest_id": dest_warehouse.lot_stock_id.id,
                "origin": origin,
                "move_ids": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom": product.uom_id.id,
                            "product_uom_qty": qty,
                            "location_id": source_location.id,
                            "location_dest_id": dest_warehouse.lot_stock_id.id,
                        }
                    )
                ],
            }
        )
        picking.action_confirm()
        picking.action_assign()
        return picking

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.other_company = cls.env["res.company"].create({"name": "SGS QA Other"})
        cls.uom_unit = cls.env.ref("uom.product_uom_unit")

        # Use unique QA names/codes so fixtures stay isolated and coexist with --with-demo WH-A/WH-B.
        cls.a, cls.b = cls.env["stock.warehouse"].create(
            [
                {"name": "SGS QA WH-A", "code": "SGQA", "company_id": cls.company.id},
                {"name": "SGS QA WH-B", "code": "SGQB", "company_id": cls.company.id},
            ]
        )
        cls.wh_a = cls.a
        cls.wh_b = cls.b
        cls.other_wh = cls.env["stock.warehouse"].with_company(cls.other_company).create(
            {
                "name": "SGS QA C",
                "code": "SGQC",
                "company_id": cls.other_company.id,
            }
        )

        chat = "stock.group_stock_user,sgs.group_sgs_chat_user"
        approver = "stock.group_stock_user,sgs.group_sgs_transfer_approver"

        cls.staff_a = cls._create_qa_actor("sgs_qa_staff_a", chat, cls.a)
        cls.staff_b = cls._create_qa_actor("sgs_qa_staff_b", chat, cls.b)
        cls.manager = cls._create_qa_actor("sgs_qa_manager_a", approver, cls.a | cls.b)
        cls.manager_a = cls.manager
        cls.limited = cls._create_qa_actor("sgs_qa_limited", approver, cls.a)
        cls.reader = cls._create_qa_actor("sgs_qa_reader", chat, cls.a | cls.b)
        cls.multi = cls._create_qa_actor(
            "sgs_qa_multi",
            chat,
            cls.other_wh,
            companies=cls.company | cls.other_company,
        )

        Location = cls.env["stock.location"]
        cls.zone_1 = Location.create(
            {
                "name": "Zone-1",
                "usage": "internal",
                "location_id": cls.wh_a.lot_stock_id.id,
                "company_id": cls.company.id,
            }
        )
        cls.outside_loc = Location.create(
            {
                "name": "SGS-QA-Outside-Stock",
                "usage": "internal",
                "location_id": cls.wh_a.view_location_id.id,
                "company_id": cls.company.id,
            }
        )
        cls.external_owner = cls.env["res.partner"].create({"name": "SGS QA External Owner"})

        cls.sku_std_01 = cls._create_storable_product(
            name="SGS QA Sữa Tươi Hộp 1L",
            default_code="SKU-STD-01",
            barcode="8938880001011",
        )
        cls.sku_dup_01 = cls._create_storable_product(
            name="SGS QA Nước Khoáng 500ml",
            default_code="SKU-DUP-01",
            barcode="8938880001028",
        )
        cls.sku_dup_02 = cls._create_storable_product(
            name="SGS QA Nước Khoáng 1500ml",
            default_code="SKU-DUP-02",
            barcode="8938880001035",
        )
        cls.sku_no_stock = cls._create_storable_product(
            name="SGS QA Trà Xanh 350ml",
            default_code="SKU-NO-STOCK",
            barcode="8938880001042",
        )
        cls.sku_neg_stock = cls._create_storable_product(
            name="SGS QA Cà Phê Lon 240ml",
            default_code="SKU-NEG-STOCK",
            barcode="8938880001059",
        )
        cls.sku_bc_dup = cls._create_storable_product(
            name="SGS QA Barcode Duplicate Probe",
            default_code="SKU-BC-DUP",
            barcode="8938880001999",
        )

        # tester.md §11.4 stock matrix for SKU-STD-01 at WH-A -> (20, 5, 15).
        cls._apply_inventory(cls.sku_std_01, cls.wh_a.lot_stock_id, 12.0)
        cls._apply_inventory(cls.sku_std_01, cls.zone_1, 8.0)
        cls._apply_inventory(cls.sku_std_01, cls.outside_loc, 25.0)
        cls._apply_inventory(cls.sku_std_01, cls.wh_a.lot_stock_id, 7.0, owner=cls.external_owner)
        cls._reserve_internal(cls.sku_std_01, cls.wh_a.lot_stock_id, cls.wh_b, 3.0, "QA-RES-STOCK")
        cls._reserve_internal(cls.sku_std_01, cls.zone_1, cls.wh_b, 2.0, "QA-RES-ZONE1")

        # Seed SKU-NEG-STOCK (-2/0/-2) via standard validated outgoing picking.
        customer_loc = cls.env.ref("stock.stock_location_customers")
        out_picking = cls.env["stock.picking"].create(
            {
                "picking_type_id": cls.wh_a.out_type_id.id,
                "location_id": cls.wh_a.lot_stock_id.id,
                "location_dest_id": customer_loc.id,
                "origin": "QA-NEG-STOCK",
                "move_ids": [
                    Command.create(
                        {
                            "product_id": cls.sku_neg_stock.id,
                            "product_uom": cls.sku_neg_stock.uom_id.id,
                            "product_uom_qty": 2.0,
                            "quantity": 2.0,
                            "location_id": cls.wh_a.lot_stock_id.id,
                            "location_dest_id": customer_loc.id,
                        }
                    )
                ],
            }
        )
        out_picking.action_confirm()
        out_picking.with_context(skip_backorder=True).button_validate()

    @classmethod
    def aggregate_stock(cls, env, product, warehouse):
        """Return (on_hand, reserved, unreserved) under env.user (no sudo)."""
        wh = env.user._sgs_check_warehouse_access(warehouse.id)
        rows = env["stock.quant"]._read_group(
            [
                ("product_id", "=", product.id),
                ("location_id", "child_of", wh.lot_stock_id.id),
                ("owner_id", "=", False),
            ],
            aggregates=["quantity:sum", "reserved_quantity:sum"],
        )
        on_hand = float(rows[0][0] or 0.0) if rows else 0.0
        reserved = float(rows[0][1] or 0.0) if rows else 0.0
        return on_hand, reserved, on_hand - reserved
