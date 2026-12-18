import logging
from uuid import uuid4

from odoo import http
from odoo.exceptions import AccessError
from odoo.http import request

_logger = logging.getLogger(__name__)


class SgsDashboard(http.Controller):
    @http.route("/sgs/home/summary", type="jsonrpc", auth="user", methods=["POST"])
    def summary(self, **extra):
        return self._response(request.env, extra)

    def _response(self, env, extra):
        trace = uuid4().hex
        data, error = None, None
        try:
            env.user._sgs_check_chat_access()
            if extra:
                error = "INVALID_INPUT"
            else:
                data = self._summary(env)
        except AccessError:
            error = "ACCESS_DENIED"
        if error:
            _logger.info("SGS dashboard %s %s", trace, error)
        return {
            "status": "error" if error else "ok", "data": data,
            "error_code": error, "message": "", "correlation_id": trace,
        }

    def _check_scope(self, env):
        # The MVP supports unrestricted or company-only read rules.
        # A finer-grained domain might silently exclude stock from the totals.
        for name in ("stock.location", "stock.quant"):
            env[name].check_access("read")
            domain = env["ir.rule"]._compute_domain(name, "read")
            if domain.is_true():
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

    def _summary(self, env):
        user = env.user
        company = env.company.id
        warehouses = env["stock.warehouse"].search([
            ("id", "in", user.allowed_warehouse_ids.ids),
            ("company_id", "=", company), ("active", "=", True),
        ], order="name, id")
        if not warehouses:
            return {"warehouses": [], "products": []}

        self._check_scope(env)
        products = env["product.product"].search([
            ("default_code", "=like", "SKU-%"), ("active", "=", True),
            ("company_id", "in", [False, company]), ("type", "=", "consu"),
            ("tracking", "=", "none"), ("is_storable", "=", True),
            ("uom_id", "=", env.ref("uom.product_uom_unit").id),
        ], order="default_code, id")
        stocks = {p.id: {} for p in products}
        for warehouse in warehouses:
            wh = user._sgs_check_warehouse_access(warehouse.id)
            root = wh.lot_stock_id
            if not root or not root.active or root.usage != "internal" or root.company_id != env.company:
                raise AccessError(env._("Invalid warehouse scope."))
            if not products:
                continue
            grouped = env["stock.quant"]._read_group([
                ("product_id", "in", products.ids), ("company_id", "=", company),
                ("location_id", "child_of", root.id), ("location_id.active", "=", True),
                ("location_id.usage", "=", "internal"), ("owner_id", "=", False),
            ], groupby=["product_id"], aggregates=["quantity:sum", "reserved_quantity:sum"])
            for product, qty, reserved in grouped:
                stocks[product.id][str(wh.id)] = [qty or 0, reserved or 0]
        return {
            "warehouses": [{"id": w.id, "name": w.name} for w in warehouses],
            "products": [{
                "id": p.id, "sku": p.default_code,
                "name": p.with_context(display_default_code=False).display_name,
                "stock": stocks[p.id],
            } for p in products],
        }
