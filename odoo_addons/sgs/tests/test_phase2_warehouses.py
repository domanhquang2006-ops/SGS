from odoo.tests.common import TransactionCase, tagged


@tagged("post_install", "-at_install", "sgs", "sgs_phase2_wh")
class TestSgsPhase2Warehouses(TransactionCase):
    """Tests for SGS-23: Phase 2 module dependencies, 3 warehouses, Transit location, and 2-stage routes."""

    def _qty_in_location(self, product, location):
        rows = self.env["stock.quant"]._read_group(
            [
                ("product_id", "=", product.id),
                ("location_id", "child_of", location.id),
                ("owner_id", "=", False),
            ],
            aggregates=["quantity:sum"],
        )
        return float(rows[0][0] or 0.0) if rows else 0.0

    def test_phase2_dependencies_and_route_groups_loaded(self):
        """SGS-23: purchase, sale_management, stock_account are installed and multi-step routes enabled."""
        installed = self.env["ir.module.module"].search(
            [
                ("name", "in", ["purchase", "sale_management", "stock_account"]),
                ("state", "=", "installed"),
            ]
        )
        self.assertEqual(set(installed.mapped("name")), {"purchase", "sale_management", "stock_account"})
        for model_name in ("purchase.order", "sale.order", "account.move"):
            self.assertIn(model_name, self.env)

        stock_user = self.env.ref("stock.group_stock_user")
        self.assertIn(self.env.ref("stock.group_stock_multi_locations"), stock_user.implied_ids)
        self.assertIn(self.env.ref("stock.group_adv_location"), stock_user.implied_ids)

    def test_three_warehouses_transit_and_resupply_routes(self):
        """SGS-23 (FR-WH-001): WH-CENTRAL, WH-HN, WH-HCM, Transit location, and 2-stage routes exist."""
        main_company = self.env.ref("base.main_company")
        wh_central = self.env.ref("sgs.warehouse_wh_central")
        wh_hn = self.env.ref("sgs.warehouse_wh_hn")
        wh_hcm = self.env.ref("sgs.warehouse_wh_hcm")

        self.assertEqual([wh_central.name, wh_hn.name, wh_hcm.name], ["WH-CENTRAL", "WH-HN", "WH-HCM"])
        self.assertEqual([wh_central.code, wh_hn.code, wh_hcm.code], ["WHC", "WHHN", "WHHCM"])
        for wh in (wh_central, wh_hn, wh_hcm):
            self.assertTrue(wh.active)
            self.assertEqual(wh.company_id, main_company)
            self.assertEqual(wh.lot_stock_id.usage, "internal")
            self.assertTrue(wh.int_type_id.exists())

        self.assertEqual(len({wh_central.lot_stock_id.id, wh_hn.lot_stock_id.id, wh_hcm.lot_stock_id.id}), 3)

        transit = main_company.internal_transit_location_id
        self.assertTrue(transit.exists())
        self.assertEqual(transit.usage, "transit")

        for regional in (wh_hn, wh_hcm):
            self.assertIn(wh_central, regional.resupply_wh_ids)
            routes = regional.resupply_route_ids.filtered(lambda r: r.supplier_wh_id == wh_central)
            self.assertEqual(len(routes), 1)
            self.assertEqual(len(routes.rule_ids), 2)
            pairs = {
                (rule.location_src_id.id, rule.location_dest_id.id)
                for rule in routes.mapped("rule_ids").filtered(lambda r: r.active)
            }
            self.assertIn((wh_central.lot_stock_id.id, transit.id), pairs)
            self.assertIn((transit.id, regional.lot_stock_id.id), pairs)

    def test_two_stage_transfer_via_transit_flow(self):
        """Run the same Replenish wizard used by warehouse staff for both regions."""
        central = self.env.ref("sgs.warehouse_wh_central")
        transit = central.company_id.internal_transit_location_id
        for region in ("hn", "hcm"):
            regional = self.env.ref(f"sgs.warehouse_wh_{region}")
            with self.subTest(warehouse=regional.code):
                self._check_replenishment(central, transit, regional)

    def _check_replenishment(self, central, transit, regional):
        product = self.env["product.product"].create({
            "name": f"Transit probe {regional.code}", "type": "consu", "is_storable": True,
        })
        source = central.lot_stock_id
        destination = regional.lot_stock_id
        self.env["stock.quant"].with_context(inventory_mode=True).create({
            "product_id": product.id, "location_id": source.id, "inventory_quantity": 20,
        }).action_apply_inventory()
        route = regional.resupply_route_ids.filtered(lambda r: r.supplier_wh_id == central)
        self.assertEqual(len(route), 1)
        self.env["product.replenish"].with_context(default_product_id=product.id).create({
            "warehouse_id": regional.id, "route_id": route.id, "quantity": 10,
        }).launch_replenishment()

        moves = self.env["stock.move"].search([
            ("product_id", "=", product.id), ("state", "not in", ["done", "cancel"]),
        ])
        self.assertEqual(len(moves), 2)
        outbound = moves.filtered(lambda move: move.location_id == source)
        inbound = moves.filtered(lambda move: move.location_dest_id == destination)
        self.assertEqual(outbound.location_dest_id, transit)
        self.assertEqual(inbound.location_id, transit)
        self.assertIn(outbound, inbound.move_orig_ids)
        self.assertNotEqual(outbound.picking_id, inbound.picking_id)

        for move, expected in ((outbound, [10, 10, 0]), (inbound, [10, 0, 10])):
            picking = move.picking_id
            picking.action_assign()
            self.assertEqual(picking.state, "assigned")
            picking.button_validate()
            self.assertEqual(picking.state, "done")
            quantities = [self._qty_in_location(product, loc) for loc in (source, transit, destination)]
            self.assertEqual(quantities, expected)
