"""Record barcode scans on native Odoo picking lines and inventory counts."""
from odoo.exceptions import AccessError

from .inventory_service import product_domain

_MAX_ID = 2147483647
_PLACE = ("location_id", "location_dest_id", "package_id", "result_package_id", "owner_id")


class ScanError(Exception):
    """Expected rejection. The code is part of the SGS-33 contract."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def open_document(env, scope, reference):
    _check_request(env, scope)
    reference = _clean_text(reference)
    if scope == "picking":
        return _picking_data(_find_picking(env, [("name", "=", reference)]))
    return _inventory_data(_find_location(env, [
        "|", ("barcode", "=", reference),
        "&", ("barcode", "=", False), ("complete_name", "=", reference),
    ]))


def scan_barcode(env, scope, document_id, barcode):
    _check_request(env, scope)
    if type(document_id) is not int or not 0 < document_id <= _MAX_ID:
        raise ScanError("INVALID_INPUT")
    barcode = _clean_text(barcode)
    find = _find_picking if scope == "picking" else _find_location
    document = find(env, [("id", "=", document_id)])
    product = env["product.product"].search([
        ("barcode", "=", barcode), ("company_id", "in", [False, env.company.id]),
    ], limit=1)
    if not product:
        raise ScanError("BARCODE_NOT_FOUND")
    if scope == "picking":
        line_id = _scan_picking(document, product)
        return {**_picking_data(document), "line_id": line_id}
    line_id = _scan_inventory(document, product)
    return {**_inventory_data(document), "line_id": line_id}


def _check_request(env, scope):
    if not env.user.has_groups("sgs.group_sgs_warehouse,sgs.group_sgs_scm_manager"):
        raise AccessError(env._("Bạn không có quyền quét mã."))
    if scope not in ("picking", "inventory"):
        raise ScanError("INVALID_INPUT")


def _clean_text(value):
    if type(value) is not str or not 0 < len(value.strip()) <= 128:
        raise ScanError("INVALID_INPUT")
    return value.strip()


def _line(record, product, done, demand):
    return {
        "id": record.id,
        "sku": product.default_code or product.barcode or product.name,
        "name": product.with_context(display_default_code=False).display_name,
        "uom": product.uom_id.name, "done": done, "demand": demand,
    }


def _find_picking(env, domain):
    picking = env["stock.picking"].search(domain + [("company_id", "=", env.company.id)], limit=1)
    if not picking:
        raise ScanError("NOT_FOUND")
    env.user._sgs_check_warehouse_access(picking.picking_type_id.warehouse_id.id)
    if picking.picking_type_code not in ("incoming", "outgoing", "internal"):
        raise ScanError("UNSUPPORTED_SCOPE")
    if picking.state in ("draft", "done", "cancel"):
        raise ScanError("BUSINESS_CONDITION_CHANGED")
    return picking


def _open_moves(picking):
    return picking.move_ids.filtered(lambda m: m.state not in ("done", "cancel") and m.product_qty > 0)


def _scanned(move):
    # move.quantity also contains reserved goods that nobody has scanned yet.
    lines = move.move_line_ids.filtered("picked")
    return move.product_id.uom_id.round(sum(lines.mapped("quantity_product_uom")))


def _picking_data(picking):
    lines = []
    for move in _open_moves(picking):
        done = _scanned(move)
        if move.product_id.uom_id.compare(done, move.product_qty) > 0:
            raise ScanError("BUSINESS_CONDITION_CHANGED")
        lines.append(_line(move, move.product_id, min(done, move.product_qty), move.product_qty))
    return {
        "id": picking.id, "reference": picking.name,
        "warehouse": picking.picking_type_id.warehouse_id.name,
        "operation": picking.picking_type_code, "lines": lines,
    }


def _scan_picking(picking, product):
    moves = _open_moves(picking).filtered(lambda m: m.product_id == product)
    if not moves:
        raise ScanError("WRONG_SKU")
    if product.tracking != "none":
        raise ScanError("UNSUPPORTED_SCOPE")
    moves = moves.filtered(lambda m: product.uom_id.compare(_scanned(m) + 1, m.product_qty) <= 0)
    if not moves:
        raise ScanError("EXCEEDS_DEMAND")
    for move in moves:
        if _pick_unit(move):
            return move.id
    raise ScanError("BUSINESS_CONDITION_CHANGED")


def _pick_unit(move):
    """Move one base unit from the reserved line to the picked line."""
    unit = move.product_id.uom_id
    values = {**move._prepare_move_line_vals(), "product_uom_id": unit.id, "quantity": 1, "picked": True}
    held = move.move_line_ids.filtered(
        lambda line: not line.picked and unit.compare(line.quantity_product_uom, 1) >= 0
    )[:1]
    if held:
        values.update({name: held[name].id for name in _PLACE})
        remaining = unit.round(held.quantity_product_uom - 1)
        # Release first, otherwise one unit would briefly be reserved twice.
        if unit.is_zero(remaining):
            held.unlink()
        else:
            held.write({"product_uom_id": unit.id, "quantity": remaining})
    elif not move._should_bypass_reservation():
        return False
    picked = move.move_line_ids.filtered(
        lambda line: line.picked and line.product_uom_id == unit
        and all(line[name].id == values.get(name, False) for name in _PLACE)
    )[:1]
    if picked:
        picked.quantity += 1
    else:
        move.env["stock.move.line"].create(values)
    # Odoo skips this for new lines coming from a supplier.
    move._recompute_state()
    return True


def _find_location(env, domain):
    location = env["stock.location"].search(domain + [
        ("usage", "=", "internal"), ("company_id", "=", env.company.id),
    ], limit=1)
    if not location:
        raise ScanError("NOT_FOUND")
    env.user._sgs_check_warehouse_access(location.warehouse_id.id)
    return location


def _count_lines(location):
    env = location.env
    return env["stock.quant"].search([
        ("location_id", "=", location.id), ("company_id", "=", env.company.id),
        ("owner_id", "=", False), ("package_id", "=", False),
        ("product_id", "any", product_domain(env)),
    ], order="id")


def _counted(quant):
    return quant.inventory_quantity if quant.inventory_quantity_set else 0


def _inventory_data(location):
    return {
        "id": location.id, "reference": location.barcode or location.complete_name,
        "warehouse": location.warehouse_id.name, "operation": "inventory",
        "lines": [_line(q, q.product_id, _counted(q), None) for q in _count_lines(location)],
    }


def _scan_inventory(location, product):
    if not product.filtered_domain(product_domain(location.env)):
        raise ScanError("UNSUPPORTED_SCOPE")
    quant = _count_lines(location).filtered(lambda q: q.product_id == product)[:1]
    if quant:
        quant.with_context(inventory_mode=True).write({
            "inventory_quantity": _counted(quant) + 1, "inventory_quantity_set": True,
        })
    else:
        quant = location.env["stock.quant"].with_context(inventory_mode=True).create({
            "product_id": product.id, "location_id": location.id, "inventory_quantity": 1,
        })
    return quant.id
