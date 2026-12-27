"""POC-04 experiment script for Odoo 19.0 Community (`stock` + `stock_account`).

Run inside the `odoo:19.0` container against a disposable DB with `stock_account` installed:
    docker compose -p sgs-team -f docker-compose.yml -f docker-compose.team.yml \
        run --rm -T web odoo shell -d sgs_poc04 --no-http < scripts/poc04_odoo19_valuation_barcode.py

This script:
  A. Introspects real Odoo 19.0 Community `stock_account` & `stock.move.line` models/fields/sources.
  B. Runs the parallel FIFO & AVCO 2-lot experiment (10 @ 100,000 + 10 @ 120,000 -> deliver 12).
  C. Runs the `stock.move.line` Barcode scan experiment (+1, block wrong SKU, block > demand, validate).
  D. Always rolls back the database transaction so it is safe and repeatable on `sgs_poc04`.
"""
from __future__ import annotations

import json
from pathlib import Path

import odoo
from odoo import Command


def _model_fields_summary(model_name: str, candidates: list[str]) -> dict:
    if model_name not in env.registry:
        return {"exists": False, "fields": {}}
    model = env[model_name]
    out = {}
    for fname in candidates:
        if fname in model._fields:
            field = model._fields[fname]
            info = {"type": field.type}
            if field.type == "selection":
                sel = field.selection(model) if callable(field.selection) else field.selection
                info["selection"] = list(sel) if sel else []
            out[fname] = info
    return {"exists": True, "fields": out}


def _inspect_stock_account_sources() -> list[str]:
    base = Path("/usr/lib/python3/dist-packages/odoo/addons/stock_account/models")
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.glob("*.py"))


def _apply_cost_category(name: str, cost_method: str):
    vals = {"name": name, "property_cost_method": cost_method}
    cat_model = env["product.category"]
    if "property_valuation" in cat_model._fields:
        sel = cat_model._fields["property_valuation"].selection
        options = [k for k, _ in (sel(cat_model) if callable(sel) else sel)]
        if "periodic" in options:
            vals["property_valuation"] = "periodic"
        elif "manual_periodic" in options:
            vals["property_valuation"] = "manual_periodic"
    return cat_model.create(vals)


def _receive_lot(wh, supplier_loc, product, qty: float, unit_price: float, origin: str):
    picking = env["stock.picking"].create({
        "picking_type_id": wh.in_type_id.id,
        "location_id": supplier_loc.id,
        "location_dest_id": wh.lot_stock_id.id,
        "origin": origin,
        "move_ids": [Command.create({
            "product_id": product.id,
            "product_uom": product.uom_id.id,
            "product_uom_qty": qty,
            "price_unit": unit_price,
            "location_id": supplier_loc.id,
            "location_dest_id": wh.lot_stock_id.id,
        })],
    })
    picking.action_confirm()
    for move in picking.move_ids:
        move.quantity = qty
        if "picked" in move._fields:
            move.picked = True
    picking.button_validate()
    # Odoo 19 stock_account derives standalone move value from product.value
    # (when no purchase_stock PO line / account.move invoice is linked).
    if "product.value" in env.registry:
        for move in picking.move_ids:
            env["product.value"].create({
                "product_id": product.id,
                "move_id": move.id,
                "value": qty * unit_price,
                "description": f"POC-04 {origin}: {qty} x {unit_price}",
            })
            move._set_value()
    return picking


def _deliver(wh, customer_loc, product, qty: float, origin: str):
    picking = env["stock.picking"].create({
        "picking_type_id": wh.out_type_id.id,
        "location_id": wh.lot_stock_id.id,
        "location_dest_id": customer_loc.id,
        "origin": origin,
        "move_ids": [Command.create({
            "product_id": product.id,
            "product_uom": product.uom_id.id,
            "product_uom_qty": qty,
            "location_id": wh.lot_stock_id.id,
            "location_dest_id": customer_loc.id,
        })],
    })
    picking.action_confirm()
    picking.action_assign()
    for move in picking.move_ids:
        move.quantity = qty
        if "picked" in move._fields:
            move.picked = True
    picking.button_validate()
    return picking


def _snapshot_valuation(product, moves):
    snap = {
        "standard_price": product.standard_price,
        "qty_available": product.qty_available,
        "move_fields": [],
    }
    for key in ("avg_cost", "value_svl", "quantity_svl", "total_value"):
        if key in product._fields:
            snap[key] = getattr(product, key)

    if "stock.valuation.layer" in env.registry:
        svls = env["stock.valuation.layer"].search([("product_id", "=", product.id)], order="id")
        snap["svl_rows"] = [
            {
                "id": s.id,
                "quantity": s.quantity,
                "unit_cost": s.unit_cost,
                "value": s.value,
                "remaining_qty": s.remaining_qty,
                "remaining_value": s.remaining_value,
                "description": s.description,
            }
            for s in svls
        ]
        snap["svl_out_value"] = sum(s.value for s in svls if s.quantity < 0)
        snap["svl_remaining_value"] = sum(s.value for s in svls)
        snap["svl_remaining_qty"] = sum(s.quantity for s in svls)
    else:
        snap["svl_rows"] = None

    for m in moves:
        row = {
            "origin": m.origin,
            "qty": m.quantity,
            "price_unit": m.price_unit,
            "state": m.state,
        }
        for field in ("value", "remaining_qty", "remaining_value", "is_in", "is_out", "to_refund"):
            if field in m._fields:
                row[field] = getattr(m, field)
        snap["move_fields"].append(row)
    return snap


def _scan_barcode(picking, barcode: str):
    product = env["product.product"].search([("barcode", "=", barcode), ("active", "=", True)], limit=1)
    if not product:
        return {"ok": False, "error": "BARCODE_NOT_FOUND"}
    move = picking.move_ids.filtered(lambda m: m.product_id == product)[:1]
    if not move:
        return {"ok": False, "error": "WRONG_SKU"}
    demand = move.product_uom_qty
    current_done = sum(move.move_line_ids.mapped("quantity"))
    if current_done + 1.0 > demand:
        return {"ok": False, "error": "EXCEEDS_DEMAND", "done": current_done, "demand": demand}
    line = move.move_line_ids[:1]
    if line:
        line.quantity = line.quantity + 1.0
        if "picked" in line._fields:
            line.picked = True
    else:
        vals = {
            "picking_id": picking.id,
            "move_id": move.id,
            "product_id": product.id,
            "product_uom_id": product.uom_id.id,
            "location_id": move.location_id.id,
            "location_dest_id": move.location_dest_id.id,
            "quantity": 1.0,
        }
        if "picked" in env["stock.move.line"]._fields:
            vals["picked"] = True
        env["stock.move.line"].create(vals)
    new_done = sum(move.move_line_ids.mapped("quantity"))
    return {"ok": True, "done": new_done, "demand": demand}


def main():
    result = {
        "odoo_version": odoo.release.version,
        "stock_account_installed": env["ir.module.module"].search_count([
            ("name", "=", "stock_account"), ("state", "=", "installed")
        ]) == 1,
        "stock_account_model_files": _inspect_stock_account_sources(),
        "models": {
            "stock.valuation.layer": _model_fields_summary(
                "stock.valuation.layer",
                ["product_id", "quantity", "unit_cost", "value", "remaining_qty", "remaining_value", "stock_move_id"],
            ),
            "product.value": _model_fields_summary(
                "product.value",
                ["product_id", "move_id", "lot_id", "value", "current_value", "date", "user_id", "description"],
            ),
            "product.category": _model_fields_summary(
                "product.category",
                ["property_cost_method", "property_valuation"],
            ),
            "product.product": _model_fields_summary(
                "product.product",
                ["standard_price", "avg_cost", "value_svl", "quantity_svl", "total_value", "qty_available", "lot_valuated"],
            ),
            "stock.move": _model_fields_summary(
                "stock.move",
                ["price_unit", "value", "remaining_qty", "remaining_value", "is_in", "is_out", "stock_valuation_layer_ids", "account_move_id", "account_move_ids"],
            ),
            "stock.move.line": _model_fields_summary(
                "stock.move.line",
                ["picking_id", "move_id", "product_id", "quantity", "picked", "qty_done", "location_id", "location_dest_id"],
            ),
        },
        "valuation_experiment": {},
        "barcode_experiment": {},
    }

    if not result["stock_account_installed"]:
        print("=== POC-04 RESULT JSON ===")
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return

    try:
        wh = env["stock.warehouse"].search([("company_id", "=", env.company.id)], limit=1)
        supplier_loc = env.ref("stock.stock_location_suppliers")
        customer_loc = env.ref("stock.stock_location_customers")
        sub_loc = env["stock.location"].create({
            "name": "POC04-Zone-B",
            "usage": "internal",
            "location_id": wh.lot_stock_id.id,
            "company_id": env.company.id,
        })

        for label, method, barcode in (
            ("fifo", "fifo", "8936999040011"),
            ("average", "average", "8936999040028"),
        ):
            cat = _apply_cost_category(f"SGS POC-04 {label.upper()}", method)
            prod = env["product.product"].create({
                "name": f"SGS POC-04 {label.upper()} SKU",
                "default_code": f"SKU-POC04-{label.upper()}",
                "barcode": barcode,
                "type": "consu",
                "is_storable": True,
                "categ_id": cat.id,
            })
            p1 = _receive_lot(wh, supplier_loc, prod, 10.0, 100000.0, f"POC04-{label}-LOT1")
            p2 = _receive_lot(wh, supplier_loc, prod, 10.0, 120000.0, f"POC04-{label}-LOT2")
            prod.invalidate_recordset()
            unit_cost_before_out = prod.standard_price
            avg_cost_before_out = prod.avg_cost if "avg_cost" in prod._fields else None
            total_val_before_out = prod.total_value if "total_value" in prod._fields else None
            p3 = _deliver(wh, customer_loc, prod, 12.0, f"POC04-{label}-OUT12")
            moves = p1.move_ids | p2.move_ids | p3.move_ids
            prod.invalidate_recordset()
            snap = _snapshot_valuation(prod, moves)
            snap["before_out"] = {
                "standard_price": unit_cost_before_out,
                "avg_cost": avg_cost_before_out,
                "total_value": total_val_before_out,
            }
            snap["out_cogs_value"] = sum(m.value for m in p3.move_ids)
            snap["remaining_value_sum"] = sum(m.remaining_value for m in (p1.move_ids | p2.move_ids))
            result["valuation_experiment"][label] = snap

        # Barcode experiment on internal transfer (demand = 2 of FIFO SKU)
        fifo_prod = env["product.product"].search([("barcode", "=", "8936999040011")], limit=1)
        transfer = env["stock.picking"].create({
            "picking_type_id": wh.int_type_id.id,
            "location_id": wh.lot_stock_id.id,
            "location_dest_id": sub_loc.id,
            "origin": "POC04-BARCODE-INT",
            "move_ids": [Command.create({
                "product_id": fifo_prod.id,
                "product_uom": fifo_prod.uom_id.id,
                "product_uom_qty": 2.0,
                "location_id": wh.lot_stock_id.id,
                "location_dest_id": sub_loc.id,
            })],
        })
        transfer.action_confirm()
        transfer.action_assign()
        for ml in transfer.move_line_ids:
            ml.quantity = 0.0
            if "picked" in ml._fields:
                ml.picked = False

        wrong_sku = _scan_barcode(transfer, "8936999040028")
        scan_1 = _scan_barcode(transfer, "8936999040011")
        scan_2 = _scan_barcode(transfer, "8936999040011")
        scan_over = _scan_barcode(transfer, "8936999040011")
        transfer.button_validate()
        result["barcode_experiment"] = {
            "wrong_sku": wrong_sku,
            "scan_1": scan_1,
            "scan_2": scan_2,
            "scan_over": scan_over,
            "picking_state_after_validate": transfer.state,
            "move_line_qty": sum(transfer.move_line_ids.mapped("quantity")),
            "move_line_picked": all(transfer.move_line_ids.mapped("picked")) if "picked" in env["stock.move.line"]._fields else None,
        }
    finally:
        env.cr.rollback()

    print("=== POC-04 RESULT JSON ===")
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


main()
