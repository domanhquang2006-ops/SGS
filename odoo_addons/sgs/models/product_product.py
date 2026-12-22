from odoo import Command, api, models
from odoo.exceptions import ValidationError


class ProductProduct(models.Model):
    _inherit = "product.product"

    @api.model_create_multi
    def create(self, vals_list):
        cleaned = []
        for vals in vals_list:
            if isinstance(vals.get("barcode"), str):
                vals = dict(vals)
                vals["barcode"] = vals["barcode"].strip() or False
            cleaned.append(vals)
        return super().create(cleaned)

    def write(self, vals):
        if isinstance(vals.get("barcode"), str):
            vals = dict(vals)
            vals["barcode"] = vals["barcode"].strip() or False
        return super().write(vals)

    @api.constrains("barcode", "active", "company_id")
    def _check_sgs_active_barcode_uniqueness(self):
        """Enforce unique Barcode across active product variants (FR-PROD-001 / TC-SGS-022)."""
        active_with_barcode = self.filtered(lambda p: p.active and p.barcode)
        if not active_with_barcode:
            return

        seen_in_batch = []
        for product in active_with_barcode:
            barcode = product.barcode.strip()
            comp_id = product.company_id.id or False
            for prev_id, prev_barcode, prev_comp in seen_in_batch:
                if prev_barcode == barcode and (
                    not comp_id or not prev_comp or comp_id == prev_comp
                ):
                    raise ValidationError(
                        self.env._(
                            "Barcode '%(barcode)s' is already assigned to another active product variant.",
                            barcode=barcode,
                        )
                    )
            seen_in_batch.append((product.id, barcode, comp_id))

            domain = [
                ("id", "!=", product.id),
                ("active", "=", True),
                ("barcode", "=", barcode),
            ]
            if comp_id:
                domain.append(("company_id", "in", [comp_id, False]))
            duplicate = self.sudo().search(domain, limit=1)
            if duplicate:
                raise ValidationError(
                    self.env._(
                        "Barcode '%(barcode)s' is already assigned to active product '%(name)s'.",
                        barcode=barcode,
                        name=duplicate.display_name,
                    )
                )

    @api.model
    def _sgs_setup_mvp_demo_stock(self):
        """Idempotently initialize MVP demo locations and stock via standard Odoo inventory/picking workflows."""
        wh_a = self.env.ref("sgs.warehouse_wh_a", raise_if_not_found=False)
        wh_b = self.env.ref("sgs.warehouse_wh_b", raise_if_not_found=False)
        sku_std = self.env.ref("sgs.product_sku_std_01", raise_if_not_found=False)
        sku_neg = self.env.ref("sgs.product_sku_neg_stock", raise_if_not_found=False)
        ext_owner = self.env.ref("sgs.partner_sgs_external_owner", raise_if_not_found=False)
        if not (wh_a and wh_b and sku_std):
            return

        # Ensure child location under WH-A/Stock and an outside internal location
        Location = self.env["stock.location"]
        zone_1 = Location.search(
            [("name", "=", "Zone-1"), ("location_id", "=", wh_a.lot_stock_id.id)],
            limit=1,
        )
        if not zone_1:
            zone_1 = Location.create(
                {
                    "name": "Zone-1",
                    "usage": "internal",
                    "location_id": wh_a.lot_stock_id.id,
                    "company_id": wh_a.company_id.id,
                }
            )

        outside_parent_id = wh_a.view_location_id.id
        outside_loc = Location.search(
            [("name", "=", "SGS-Outside-Stock"), ("location_id", "=", outside_parent_id)],
            limit=1,
        )
        if not outside_loc:
            outside_loc = Location.create(
                {
                    "name": "SGS-Outside-Stock",
                    "usage": "internal",
                    "location_id": outside_parent_id,
                    "company_id": wh_a.company_id.id,
                }
            )

        # Idempotency guard: skip if MVP demo stock already seeded
        Quant = self.env["stock.quant"]
        existing = Quant.search_count(
            [
                ("product_id", "=", sku_std.id),
                ("location_id", "child_of", wh_a.lot_stock_id.id),
                ("owner_id", "=", False),
            ]
        )
        if existing:
            return

        # Seed positive stock using standard Odoo inventory adjustment workflow
        def _apply_inventory(product, location, qty, owner=False):
            q_vals = {
                "product_id": product.id,
                "location_id": location.id,
                "inventory_quantity": qty,
            }
            if owner:
                q_vals["owner_id"] = owner.id
            Quant.with_context(inventory_mode=True).create(q_vals).action_apply_inventory()

        # tester.md §11.4 exact matrix for SKU-STD-01:
        # - WH-A/Stock (owner=False): 12 on hand, 3 reserved
        # - WH-A/Stock/Zone-1 (owner=False): 8 on hand, 2 reserved
        # - Outside internal location (owner=False): 25 on hand, 0 reserved (excluded)
        # - WH-A/Stock (external owner): 7 on hand, 0 reserved (excluded)
        _apply_inventory(sku_std, wh_a.lot_stock_id, 12.0)
        _apply_inventory(sku_std, zone_1, 8.0)
        _apply_inventory(sku_std, outside_loc, 25.0)
        if ext_owner:
            _apply_inventory(sku_std, wh_a.lot_stock_id, 7.0, owner=ext_owner)

        # Reserve 3 units in WH-A/Stock and 2 units in Zone-1 through standard Odoo picking assign
        Picking = self.env["stock.picking"]
        internal_type = wh_a.int_type_id
        for src_loc, reserve_qty, origin in (
            (wh_a.lot_stock_id, 3.0, "SGS-MVP-DEMO-RES-STOCK"),
            (zone_1, 2.0, "SGS-MVP-DEMO-RES-ZONE1"),
        ):
            picking = Picking.create(
                {
                    "picking_type_id": internal_type.id,
                    "location_id": src_loc.id,
                    "location_dest_id": wh_b.lot_stock_id.id,
                    "origin": origin,
                    "move_ids": [
                        Command.create(
                            {
                                "product_id": sku_std.id,
                                "product_uom": sku_std.uom_id.id,
                                "product_uom_qty": reserve_qty,
                                "location_id": src_loc.id,
                                "location_dest_id": wh_b.lot_stock_id.id,
                            }
                        )
                    ],
                }
            )
            picking.action_confirm()
            picking.action_assign()

        # Seed SKU-NEG-STOCK (-2/0/-2) via standard validated outgoing transfer from empty WH-A/Stock
        if sku_neg:
            customer_loc = self.env.ref("stock.stock_location_customers")
            out_picking = Picking.create(
                {
                    "picking_type_id": wh_a.out_type_id.id,
                    "location_id": wh_a.lot_stock_id.id,
                    "location_dest_id": customer_loc.id,
                    "origin": "SGS-MVP-DEMO-NEG-STOCK",
                    "move_ids": [
                        Command.create(
                            {
                                "product_id": sku_neg.id,
                                "product_uom": sku_neg.uom_id.id,
                                "product_uom_qty": 2.0,
                                "quantity": 2.0,
                                "location_id": wh_a.lot_stock_id.id,
                                "location_dest_id": customer_loc.id,
                            }
                        )
                    ],
                }
            )
            out_picking.action_confirm()
            out_picking.with_context(skip_backorder=True).button_validate()

        # Seed distinct stock for two variants sharing one product.template (tester.md §11.4 / TC-SGS-014)
        var_tmpl = self.env.ref("sgs.product_tmpl_sgs_variant_pair", raise_if_not_found=False)
        if var_tmpl and len(var_tmpl.product_variant_ids) >= 2:
            variants = var_tmpl.product_variant_ids.sorted("id")
            v1, v2 = variants[0], variants[1]
            v1.write({"default_code": "SKU-VAR-S", "barcode": "8936000001080"})
            v2.write({"default_code": "SKU-VAR-L", "barcode": "8936000001097"})
            _apply_inventory(v1, wh_a.lot_stock_id, 10.0)
            _apply_inventory(v2, wh_a.lot_stock_id, 4.0)

        # Assign demo warehouses to demo users if present
        staff_a = self.env.ref("sgs.user_sgs_demo_staff_a", raise_if_not_found=False)
        staff_b = self.env.ref("sgs.user_sgs_demo_staff_b", raise_if_not_found=False)
        manager_a = self.env.ref("sgs.user_sgs_demo_manager_a", raise_if_not_found=False)
        if staff_a:
            staff_a.write({"allowed_warehouse_ids": [Command.set([wh_a.id])]})
        if staff_b:
            staff_b.write({"allowed_warehouse_ids": [Command.set([wh_b.id])]})
        if manager_a:
            manager_a.write({"allowed_warehouse_ids": [Command.set([wh_a.id, wh_b.id])]})
