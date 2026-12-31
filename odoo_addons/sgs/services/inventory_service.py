"""Read stock in the caller's company, warehouses and record rules."""
from math import isfinite

from odoo.fields import Domain
from odoo.exceptions import AccessError, ValidationError


def product_domain(env):
    return [
        ("active", "=", True), ("company_id", "in", [False, env.company.id]),
        ("type", "=", "consu"), ("tracking", "=", "none"), ("is_storable", "=", True),
    ]


def check_stock_scope(env):
    # Only accept known full-scope rules. Unexpected filters must fail closed.
    # A finer-grained domain might silently exclude stock from the totals.
    for name in ("stock.location", "stock.quant"):
        env[name].check_access("read")
        domain = env["ir.rule"]._compute_domain(name, "read")
        if domain.is_true():
            continue
        if env.user.has_groups("sgs.group_sgs_warehouse,sgs.group_sgs_purchase"):
            ids = env.user.allowed_warehouse_ids.ids
            scope = (Domain("location_id.warehouse_id", "in", ids) if name == "stock.quant"
                     else Domain("usage", "not in", ["internal", "view"]) | Domain("warehouse_id", "in", ids))
            company = Domain("company_id", "in", env.companies.ids + [False])
            if domain == (company & scope).optimize(env[name]):
                continue
        terms = list(domain)
        if len(terms) == 1 and isinstance(terms[0], (tuple, list)):
            field, op, value = terms[0]
            if field == "company_id" and (
                (op == "in" and env.company.id in value)
                or (op == "=" and env.company.id == value)
            ):
                continue
        raise AccessError(env._("Cannot verify full warehouse access."))


def warehouse_totals(env, warehouse_id, products):
    """Return only matching products. An empty result is valid after checking access."""
    wh = env.user._sgs_check_warehouse_access(warehouse_id)
    return stock_totals(env, wh, products)


def stock_totals(env, wh, products):
    """Aggregate company-owned internal stock after caller-specific warehouse checks."""
    wh.check_access("read")
    if not wh.active or wh.company_id != env.company:
        raise AccessError(env._("Kho không hoạt động hoặc không thuộc công ty hiện tại."))
    check_stock_scope(env)
    root = wh.lot_stock_id
    if not root or not root.active or root.usage != "internal" or root.company_id != env.company:
        raise AccessError(env._("Invalid warehouse scope."))
    if not products:
        return {}
    grouped = env["stock.quant"]._read_group([
        ("product_id", "in", products.ids), ("company_id", "=", env.company.id),
        ("location_id", "child_of", root.id), ("location_id.active", "=", True),
        ("location_id.usage", "=", "internal"), ("owner_id", "=", False),
    ], groupby=["product_id"], aggregates=["quantity:sum", "reserved_quantity:sum"])
    totals = {}
    for product, qty, reserved in grouped:
        qty, reserved = qty or 0, reserved or 0
        if not all(isfinite(n) for n in (qty, reserved, qty - reserved)):
            raise ValidationError(env._("Invalid stock total."))
        totals[product.id] = [qty, reserved]
    return totals
