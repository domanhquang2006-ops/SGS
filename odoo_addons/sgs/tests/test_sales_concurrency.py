"""Independent transactions for TC-SAL-02. Use only a disposable test DB."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from odoo import Command, api


def run_sales_race(env):
    """Confirm two SOs for the same final unit and verify one reservation."""
    if not env.cr.dbname.startswith("sgs_poc02_"):
        raise RuntimeError("Use a disposable sgs_poc02_* test database")
    registry = env.registry
    with registry.cursor() as cr:
        setup = api.Environment(cr, env.uid, {})
        wh = setup.ref("sgs.warehouse_wh_hn")
        product = setup["product.product"].create({
            "name": "SGS last unit", "type": "consu", "is_storable": True,
        })
        setup["stock.quant"].with_context(inventory_mode=True).create({
            "location_id": wh.lot_stock_id.id, "product_id": product.id, "inventory_quantity": 1,
        }).action_apply_inventory()
        orders = setup["sale.order"].create([{
            "partner_id": setup["res.partner"].create({"name": name}).id,
            "warehouse_id": wh.id,
            "order_line": [Command.create({"product_id": product.id, "product_uom_qty": 1})],
        } for name in ("Customer A", "Customer B")])
        order_ids = orders.ids
        cr.commit()

    barrier = Barrier(2, timeout=30)

    def confirm(order_id):
        with registry.cursor() as cr:
            order = api.Environment(cr, env.uid, {})["sale.order"].browse(order_id)
            barrier.wait()
            order.action_confirm()
            cr.commit()

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(confirm, order_ids))
    with registry.cursor() as cr:
        orders = api.Environment(cr, env.uid, {})["sale.order"].browse(order_ids)
        held = sorted(orders.picking_ids.move_ids.mapped("quantity"))
        if held != [0, 1] or any(line.sgs_reserved != 1 for line in orders.order_line):
            raise AssertionError(f"Unexpected simultaneous reservations: {held}")
        print("TC-SAL-02: two transactions, one reserved, one waiting")
