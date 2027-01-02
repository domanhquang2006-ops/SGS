"""Independent transactions for SGS-34. Use only a disposable test DB."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from psycopg2.errors import DeadlockDetected, SerializationFailure

from odoo import Command, api

from ..services.barcode_service import ScanError, open_document, scan_barcode


def run_scan_race(env):
    """Two users scan three units each against a demand of five."""
    if not env.cr.dbname.startswith("sgs_poc02_"):
        raise RuntimeError("Use a disposable sgs_poc02_* test database")
    registry = env.registry
    with registry.cursor() as cr:
        setup = api.Environment(cr, env.uid, {})
        wh = setup.ref("sgs.warehouse_wh_hn")
        product = setup["product.product"].create({
            "name": "SGS scan race", "default_code": "SGS-SCAN-RACE", "barcode": "SGS-SCAN-RACE",
            "type": "consu", "is_storable": True,
        })
        setup["stock.quant"].with_context(inventory_mode=True).create({
            "location_id": wh.lot_stock_id.id, "product_id": product.id, "inventory_quantity": 5,
        }).action_apply_inventory()
        place = {
            "location_id": wh.lot_stock_id.id,
            "location_dest_id": setup.ref("stock.stock_location_customers").id,
        }
        picking = setup["stock.picking"].create({
            **place, "picking_type_id": wh.out_type_id.id,
            "move_ids": [Command.create({
                **place, "product_id": product.id, "product_uom": product.uom_id.id, "product_uom_qty": 5,
            })],
        })
        picking.action_confirm()
        picking.action_assign()
        users = setup["res.users"].create([{
            "name": login, "login": login,
            "group_ids": [Command.set(setup.ref("sgs.group_sgs_warehouse").ids)],
            "allowed_warehouse_ids": [Command.set(wh.ids)],
        } for login in ("sgs_scan_race_a", "sgs_scan_race_b")])
        user_ids, picking_id, reference = users.ids, picking.id, picking.name
        cr.commit()

    barrier = Barrier(2, timeout=30)

    def scan_once(user_id):
        # Odoo retries these conflicts around every HTTP request.
        for _attempt in range(20):
            try:
                with registry.cursor() as cr:
                    scan_barcode(api.Environment(cr, user_id, {}), "picking", picking_id, "SGS-SCAN-RACE")
                    cr.commit()
                    return "ok"
            except ScanError as exc:
                return exc.code
            except (SerializationFailure, DeadlockDetected):
                continue
        return "RETRY_LIMIT"

    def scan_three(user_id):
        results = []
        for _round in range(3):
            barrier.wait()
            results.append(scan_once(user_id))
        return results

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = sorted(sum(pool.map(scan_three, user_ids), []))
    with registry.cursor() as cr:
        data = open_document(api.Environment(cr, user_ids[0], {}), "picking", reference)
        done = data["lines"][0]["done"]
    if results != ["EXCEEDS_DEMAND"] + ["ok"] * 5 or done != 5:
        raise AssertionError(f"Unexpected simultaneous scans: {results}, done={done}")
    print("SGS-34: two users, five scans recorded, one rejected")
